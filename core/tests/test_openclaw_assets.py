from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]


def test_all_runtime_skills_use_openclaw_layout():
    skill_files = sorted((REPO_ROOT / "agents").glob("*/skills/**/SKILL.md"))

    assert len(skill_files) == 8
    for skill_file in skill_files:
        text = skill_file.read_text(encoding="ascii")
        assert text.startswith("---\nname: ")
        assert "\ndescription: " in text.split("---", 2)[1]
        assert skill_file.parent.name in text.split("---", 2)[1]


def test_each_gateway_has_runtime_assets_and_template():
    for name in ("chief-of-staff", "ax-edu", "audit", "rookie"):
        assert (REPO_ROOT / "agents" / name / "AGENTS.md").is_file()
        assert (REPO_ROOT / "agents" / name / "SOUL.md").is_file()
        template = REPO_ROOT / "infra" / "openclaw" / name / "openclaw.json5.template"
        assert template.is_file()
        assert "OPENCLAW_WORKSPACE" in template.read_text(encoding="ascii")
