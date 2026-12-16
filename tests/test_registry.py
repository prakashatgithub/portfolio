from core.registry import discover


def test_discovers_seven_projects_in_order():
    projects = discover()
    assert [p.order for p in projects] == list(range(1, 8))
    assert projects[0].slug == "production-rag"
    assert len({p.slug for p in projects}) == 7
    assert all(p.status == "coming_soon" for p in projects)


def test_template_only_when_requested():
    assert "sample-project" not in {p.slug for p in discover()}
    sample = [p for p in discover(include_template=True) if p.slug == "sample-project"]
    assert sample and sample[0].is_live and sample[0].metrics()["headline"]
    module = sample[0].load_module()
    assert module.keyword_triage("burst pipe flooded the kitchen") == "Property"
