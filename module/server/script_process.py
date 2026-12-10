# This Python file uses the following encoding: utf-8
# @author runhey
# 脚本进程
# github https://github.com/runhey
import sys
import signal
import multiprocessing
from asyncio import CancelledError, Lock, TimeoutError, create_task, sleep, to_thread, wait_for
from queue import Empty
from enum import Enum

from module.logger import logger
from module.server.config_manager import ConfigManager
from module.server.script_websocket import ScriptWSManager


class ScriptState(int, Enum):
    INACTIVE = 0
    RUNNING = 1
    WARNING = 2
    UPDATING = 3


class ScriptProcess(ScriptWSManager):

    def __init__(self, config_name: str) -> None:
        super().__init__()
        if config_name not in ConfigManager.all_script_files():
            raise FileNotFoundError(f'{config_name}.json not found')
        self.config_name = config_name  # config_name
        self.log_pipe_out = None
        self.state_queue = None
        self.state: ScriptState = ScriptState.INACTIVE
        self._process = None
        self._lifecycle_lock = Lock()
        self._exit_monitor = None
        self._retired = False

    async def start(self):
        async with self._lifecycle_lock:
            if self._retired:
                return
            if self._process is not None and self._process.is_alive():
                return
            if self._process is not None:
                await self._close_process()
            log_out, log_in = multiprocessing.Pipe(False)
            state_queue = multiprocessing.Queue()
            process = multiprocessing.Process(
                target=func, args=(self.config_name, state_queue, log_in),
                name=self.config_name, daemon=True,
            )
            try:
                process.start()
            except BaseException:
                log_out.close()
                state_queue.close()
                process.close()
                raise
            finally:
                log_in.close()
            self.log_pipe_out = log_out
            self.state_queue = state_queue
            self._process = process
            self.state = ScriptState.RUNNING
            self._exit_monitor = create_task(self._monitor_exit(process))
            await self.broadcast_state({"state": self.state})

    async def _monitor_exit(self, process):
        while True:
            await sleep(0.2)
            async with self._lifecycle_lock:
                if self._process is not process:
                    return
                if process.exitcode is None:
                    continue
                exitcode = process.exitcode
                await self._close_process()
                self.state = ScriptState.INACTIVE if exitcode == 0 else ScriptState.WARNING
                await self.broadcast_state({"state": self.state, "exitcode": exitcode})
                return

    async def _close_process(self):
        self._process.join()
        self._process.close()
        self._process = None
        log_pipe = self.log_pipe_out
        self.log_pipe_out = None
        self.state_queue.close()
        self.state_queue = None
        try:
            await wait_for(self._flush_exit_logs(log_pipe), timeout=1.0)
        except TimeoutError:
            logger.warning(f'Timed out forwarding final logs for {self.config_name}')
        finally:
            log_pipe.close()

    async def _flush_exit_logs(self, log_pipe):
        while True:
            try:
                if not log_pipe.poll():
                    return
                log = log_pipe.recv()
            except (EOFError, OSError):
                return
            if log:
                await self.broadcast_log(log)

    async def stop(self):
        async with self._lifecycle_lock:
            process = self._process
            if process is not None:
                if process.is_alive():
                    process.terminate()
                    await to_thread(process.join, 0.7)
                    if process.is_alive():
                        process.kill()
                        await to_thread(process.join, 0.7)
                    if process.is_alive():
                        raise RuntimeError(f'Script {self.config_name} did not stop')
                await self._close_process()
            self.state = ScriptState.INACTIVE
            await self.broadcast_state({"state": self.state})

    async def retire(self):
        self._retired = True
        await self.stop()

    async def coroutine_broadcast_state(self):
        try:
            while 1:
                if self.state == ScriptState.INACTIVE:
                    await sleep(1)
                    continue
                await sleep(0.1)
                try:
                    if self.state_queue is None:
                        continue
                    data = self.state_queue.get_nowait()
                    if not data:
                        await sleep(0.5)
                        continue
                    if 'state' in data and data['state'] == ScriptState.WARNING:
                        self.state = ScriptState.WARNING
                    await self.broadcast_state(data)
                except Empty:
                    continue
                except Exception as e:
                    logger.error(f'Error: {e}')
                    continue
        except CancelledError as e:
            logger.warning(f'{self.config_name} state coroutine is cancelled')
            return

    async def coroutine_broadcast_log(self):
        try:
            while 1:
                if self.state == ScriptState.INACTIVE:
                    await sleep(1)
                    continue
                await sleep(0.05)
                try:
                    if self.log_pipe_out is None or not self.log_pipe_out.poll():
                        await sleep(0.3)
                        continue
                    log = self.log_pipe_out.recv()
                    if not log:
                        await sleep(0.5)
                        continue
                    await self.broadcast_log(log)
                except EOFError as e:
                    await sleep(0.5)
                    logger.warning(f'EOFError: {e}')
                    continue
                except Exception as e:
                    logger.error(f'Log Error: {e}')
                    continue
        except CancelledError as e:
            logger.warning(f'{self.config_name} log coroutine is cancelled')
            return


def func(config: str, state_queue: multiprocessing.Queue, log_pipe_in) -> None:
    def signal_handler(signum, frame):
        logger.info(f'Script {config} received signal {signum}, exiting gracefully')
        log_pipe_in.close()
        state_queue.close()
        sys.exit(0)

    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)

    def start_log() -> None:
        try:
            from module.logger import set_file_logger, set_func_logger
            set_file_logger(name=config)
            set_func_logger(log_pipe_in.send)
        except Exception as e:
            logger.exception(f'Start log error')
            logger.error(f'Error: {e}')
            raise
    start_log()
    try:
        from script import Script
        script = Script(config_name=config)
        script.state_queue = state_queue
        script.loop()
    except SystemExit as e:
        logger.info(f'Script {config} process exit')
        logger.error(f'Error: {e}')
        raise
    except Exception as e:
        logger.exception(f'Run script {config} error')
        logger.error(f'Error: {e}')
        raise


if __name__ == '__main__':
    p = ScriptProcess('oas1')
    p.start()
    from time import sleep
    sleep(10)
    logger.info(p._process.exitcode)


