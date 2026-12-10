# This Python file uses the following encoding: utf-8
# copy from alas https://github.com/LmeSzinc/AzurLaneAutoScript
import shutil
import subprocess
import sys

from deploy.config import DeployConfig, ExecutionError
from deploy.logger import logger
from deploy.utils import *


class GitManager(DeployConfig):
    @cached_property
    def git(self):
        exe = self.filepath('GitExecutable')
        if sys.platform != 'win32' and not os.path.exists(exe):
            return shutil.which('git') or 'git'
        return exe

    @staticmethod
    def remove(file):
        try:
            os.remove(file)
            logger.info(f'Removed file: {file}')
        except FileNotFoundError:
            logger.info(f'File not found: {file}')

    def git_repository_init(
            self, repo, source='origin', branch='master',
            proxy='', ssl_verify=True, keep_changes=False
    ):
        logger.hr('Git Init', 1)
        self.execute(f'"{self.git}" init')

        logger.hr('Set Git Proxy', 1)
        if proxy:
            self.execute(f'"{self.git}" config --local http.proxy {proxy}')
            self.execute(f'"{self.git}" config --local https.proxy {proxy}')
        else:
            self.execute(f'"{self.git}" config --local --unset http.proxy', allow_failure=True)
            self.execute(f'"{self.git}" config --local --unset https.proxy', allow_failure=True)

        if ssl_verify:
            self.execute(f'"{self.git}" config --local http.sslVerify true', allow_failure=True)
        else:
            self.execute(f'"{self.git}" config --local http.sslVerify false', allow_failure=True)

        logger.hr('Set Git Repository', 1)
        if not self.execute(f'"{self.git}" remote set-url {source} {repo}', allow_failure=True):
            self.execute(f'"{self.git}" remote add {source} {repo}')

        logger.hr('Fetch Repository Branch', 1)
        self.execute(f'"{self.git}" fetch {source} {branch}')

        logger.hr('Pull Repository Branch', 1)
        if keep_changes:
            previous_stash = self._git_ref('refs/stash')
            stash = None
            if self._git_ref('HEAD'):
                self.execute(f'"{self.git}" stash push')
                new_stash = self._git_ref('refs/stash')
                if new_stash != previous_stash:
                    stash = new_stash
            self.execute(f'"{self.git}" pull --ff-only {source} {branch}')
            if stash:
                if not self.execute(f'"{self.git}" stash apply --index {stash}', allow_failure=True):
                    logger.error(f'Local changes could not be restored. Resolve conflicts before starting OAS. Stash: {stash}')
                    raise ExecutionError
                if self._git_ref('refs/stash') == stash:
                    result = subprocess.run([self.git, 'stash', 'drop', 'stash@{0}'], check=False)
                    if result.returncode:
                        logger.warning(f'Could not remove temporary stash {stash}. Local changes were restored.')
        else:
            self.execute(f'"{self.git}" reset --hard {source}/{branch}')
            self.execute(f'"{self.git}" pull --ff-only {source} {branch}')

        logger.hr('Show Version', 1)
        self.execute(f'"{self.git}" --no-pager log --no-merges -1')

    def _git_ref(self, ref: str) -> str | None:
        result = subprocess.run([self.git, 'rev-parse', '--verify', '--quiet', ref],
                                capture_output=True, text=True, check=False)
        if result.returncode == 1:
            return None
        if result.returncode != 0:
            raise ExecutionError
        return result.stdout.strip()

    def git_install(self):
        logger.hr('Update Alas', 0)

        if not self.AutoUpdate:
            logger.info('AutoUpdate is disabled, skip')
            return

        self.git_repository_init(
            repo=self.Repository,
            source='origin',
            branch=self.Branch,
            proxy=self.GitProxy,
            ssl_verify=self.SSLVerify,
            keep_changes=self.KeepLocalChanges,
        )
