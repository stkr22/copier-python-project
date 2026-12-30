import json

import pytest
import yaml


def test_bake_project_default(copie):
    """Test basic project generation with default settings."""
    result = copie.copy(extra_answers={"project_name": "helloworld"})

    assert result.exit_code == 0
    assert result.exception is None
    assert result.project_dir.is_dir()
    
    # Check basic files are always present
    with open(result.project_dir / "README.md") as f:
        assert f.readline() == "# helloworld\n"


def test_bake_project_with_containers(copie):
    """Test project generation with containers enabled."""
    result = copie.copy(extra_answers={
        "project_name": "helloworld",
        "use_containers": True
    })

    assert result.exit_code == 0
    assert result.exception is None
    assert result.project_dir.is_dir()
    
    # Container-related files should be present
    container_files = [
        "Containerfile",
        ".dockerignore",
        ".github/workflows/container-build-push.yml"
    ]
    
    for file_path in container_files:
        assert (result.project_dir / file_path).exists(), f"Container file {file_path} should exist when use_containers=True"


def test_bake_project_without_containers(copie):
    """Test project generation with containers disabled."""
    result = copie.copy(extra_answers={
        "project_name": "helloworld",
        "use_containers": False
    })

    assert result.exit_code == 0
    assert result.exception is None
    assert result.project_dir.is_dir()
    
    # Container-related files should NOT be present
    container_files = [
        "Containerfile",
        ".dockerignore",
        ".github/workflows/container-build-push.yml"
    ]
    
    for file_path in container_files:
        assert not (result.project_dir / file_path).exists(), f"Container file {file_path} should not exist when use_containers=False"


def test_bake_project_with_pypi_publishing(copie):
    """Test project generation with PyPI publishing enabled."""
    result = copie.copy(extra_answers={
        "project_name": "helloworld",
        "publish_to_pypi": True
    })

    assert result.exit_code == 0
    assert result.exception is None
    assert result.project_dir.is_dir()
    
    # PyPI publishing file should be present
    pypi_file = ".github/workflows/release-to-pypi.yml"
    assert (result.project_dir / pypi_file).exists(), f"PyPI workflow {pypi_file} should exist when publish_to_pypi=True"


def test_bake_project_without_pypi_publishing(copie):
    """Test project generation with PyPI publishing disabled."""
    result = copie.copy(extra_answers={
        "project_name": "helloworld",
        "publish_to_pypi": False
    })

    assert result.exit_code == 0
    assert result.exception is None
    assert result.project_dir.is_dir()
    
    # PyPI publishing file should NOT be present
    pypi_file = ".github/workflows/release-to-pypi.yml"
    assert not (result.project_dir / pypi_file).exists(), f"PyPI workflow {pypi_file} should not exist when publish_to_pypi=False"


def test_bake_project_all_features_enabled(copie):
    """Test project generation with all optional features enabled."""
    result = copie.copy(extra_answers={
        "project_name": "helloworld",
        "use_containers": True,
        "publish_to_pypi": True
    })

    assert result.exit_code == 0
    assert result.exception is None
    assert result.project_dir.is_dir()
    
    # All optional files should be present
    optional_files = [
        "Containerfile",
        ".dockerignore",
        ".github/workflows/container-build-push.yml",
        ".github/workflows/release-to-pypi.yml"
    ]
    
    for file_path in optional_files:
        assert (result.project_dir / file_path).exists(), f"Optional file {file_path} should exist when all features are enabled"


def test_bake_project_all_features_disabled(copie):
    """Test project generation with all optional features disabled."""
    result = copie.copy(extra_answers={
        "project_name": "helloworld",
        "use_containers": False,
        "publish_to_pypi": False
    })

    assert result.exit_code == 0
    assert result.exception is None
    assert result.project_dir.is_dir()
    
    # No optional files should be present
    optional_files = [
        "Containerfile",
        ".dockerignore",
        ".github/workflows/container-build-push.yml",
        ".github/workflows/release-to-pypi.yml"
    ]
    
    for file_path in optional_files:
        assert not (result.project_dir / file_path).exists(), f"Optional file {file_path} should not exist when all features are disabled"


def test_bake_project_mixed_features(copie):
    """Test project generation with mixed feature settings."""
    result = copie.copy(extra_answers={
        "project_name": "helloworld",
        "use_containers": True,
        "publish_to_pypi": False
    })

    assert result.exit_code == 0
    assert result.exception is None
    assert result.project_dir.is_dir()
    
    # Container files should be present
    container_files = [
        "Containerfile",
        ".dockerignore",
        ".github/workflows/container-build-push.yml"
    ]
    
    for file_path in container_files:
        assert (result.project_dir / file_path).exists(), f"Container file {file_path} should exist when use_containers=True"
    
    # PyPI file should NOT be present
    pypi_file = ".github/workflows/release-to-pypi.yml"
    assert not (result.project_dir / pypi_file).exists(), f"PyPI workflow {pypi_file} should not exist when publish_to_pypi=False"


@pytest.mark.parametrize("use_containers", [True, False])
@pytest.mark.parametrize("publish_to_pypi", [True, False])
def test_ci_ok_covers_every_job(copie, use_containers, publish_to_pypi):
    """A job missing from needs could fail without blocking the merge."""
    result = copie.copy(extra_answers={
        "project_name": "helloworld",
        "use_containers": use_containers,
        "publish_to_pypi": publish_to_pypi
    })
    assert result.exception is None

    text = (result.project_dir / ".github/workflows/ci.yml").read_text()
    jobs = yaml.safe_load(text)["jobs"]
    assert set(jobs["ci-ok"]["needs"]) == set(jobs) - {"ci-ok"}
    assert ("build" in jobs) == use_containers
    assert ("packages" in jobs) == publish_to_pypi
    assert text.count("== 'stkr-release-please-bot[bot]'") == 2


def test_release_please_starts_at_the_project_version(copie):
    """The manifest and pyproject.toml must agree, or the first release gets a wrong version."""
    result = copie.copy(extra_answers={"project_name": "helloworld", "python_package_version": "0.3.0"})
    assert result.exception is None

    manifest = json.loads((result.project_dir / ".release-please-manifest.json").read_text())
    config = json.loads((result.project_dir / "release-please-config.json").read_text())
    assert manifest == {".": "0.3.0"}
    assert "'helloworld'" in config["packages"]["."]["extra-files"][0]["jsonpath"]
