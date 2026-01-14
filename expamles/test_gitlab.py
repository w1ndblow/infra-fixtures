from src.gitlab import gitlab_ci_pipeline


def test_pipeline(gitlab_ci_pipeline):
    pipeline = gitlab_ci_pipeline.from_file("frontend.yml")
    job = pipeline.get_job_by_name("Build image")
    tags = job.tags

    assert "prod" in tags[0]


def test_script_in_pipeline(bash, gitlab_ci_pipeline):
    pipeline = gitlab_ci_pipeline.from_file("docker-common.yml")
    job = pipeline.get_job_by_name(".docker-deploy")
    with bash(envvars=job.variables.update(pipeline.variables)) as s:
        for i in job.script:
            result = s.run_script_inline([i])
            assert result
        assert s.envvars.get("VERSION") == "0.0.0"
