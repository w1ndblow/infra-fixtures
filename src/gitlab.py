import os

import pytest
import yaml

import gitlab


def pytest_addoption(parser):
    group = parser.getgroup("gitlab-ci")
    group.addoption(
        "--gitlab_token",
        action="store",
        dest="gitlab_token",
        default="",
        help="token for gitlab instance",
    )
    group.addoption(
        "--dir_pipelines",
        action="store",
        dest="dir_pipelines",
        default="",
        help="directory with pipelines",
    )


@pytest.fixture
def gitlab_ci_pipeline(request):
    start_dir = os.getcwd()
    os.chdir(request.config.option.dir_pipelines)
    gl = gitlab.Gitlab(
        "https://gitlab.com/", private_token=request.config.option.gitlab_token
    )
    gl.auth()
    gitlab_lint = gl.ci_lint
    yield Pipeline(gitlab_liner=gitlab_lint)
    os.chdir(start_dir)


class Job:
    def __init__(self, name, script=[], **entries):
        self.name = name
        self.__dict__.update(entries)
        self.script = sum(
            map(
                lambda x: x
                if isinstance(x, list)
                else [
                    x,
                ],
                script,
            ),
            [],
        )

    def __repr__(self) -> str:
        return f"<gitlab_ci.ci.Job object {self.name}>"


class Pipeline:
    def __init__(self, gitlab_liner, name="", jobs=[], stages=[], enviroment={}):
        self.jobs = jobs
        self.stages = stages
        self.enviroment = enviroment
        self.name = name
        self.gitlab_liner = gitlab_liner

    def __repr__(self) -> str:
        return f"<gitlab_ci.ci.Pipeline object {self.name}>"

    def from_file(self, file_name):
        with open(file_name, "r") as current_file:
            gitlab_ci_yml = str(current_file.read())
        lint_result = self.gitlab_liner.create({"content": gitlab_ci_yml})
        if lint_result.valid:
            linted_yml_data = lint_result.merged_yaml
        return self._from_yaml(linted_yml_data)

    def _from_yaml(self, yaml_data):
        try:
            _data = yaml.safe_load(yaml_data)
        except yaml.YAMLError as exc:
            print(exc)
        for item in _data.keys():
            if item not in ["variables", "stages", None]:
                self.jobs.append(Job(item, **_data[item]))
            else:
                self.__setattr__(item, _data[item])

        return self

    def get_job_by_name(self, job_name):
        for i in self.jobs:
            if i.name == job_name:
                return i
