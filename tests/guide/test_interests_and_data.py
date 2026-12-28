import dataclasses

import pytest

from .conftest import Area, Education, career, fake_embed, load, make_data

interests, store_module, snapshot, sources, search_module = (
    load(m) for m in ("guide.interests", "guide.store", "guide.build.snapshot", "guide.build.sources", "guide.search")
)


def titles(matches):
    return [m.career.title for m in matches]


def test_ac_guide_2_1_best_match_first_with_facts(store):
    matches = interests.match_careers(store, [Area.INVESTIGATIVE, Area.REALISTIC])
    assert titles(matches) == ["Moon gardeners", "Kite welders", "Cloud shepherds"]
    assert matches[0].reason == "building and fixing 4.0 of 7, investigating 6.0 of 7"
    assert matches[1].career.typical_education.label and matches[1].career.pay_label


def test_ac_guide_2_1_shows_at_most_ten(tmp_path):
    many = [career(f"c{n}", f"Career {n:02}", f"10-{n:04}", 1000, Education.NONE) for n in range(15)]
    data = make_data(careers=make_data().careers + many, ratings={c.id: dict.fromkeys(Area, 7.0) for c in many})
    snapshot.write_snapshot(data, tmp_path / "s.sqlite", lambda ts: [fake_embed(t) for t in ts])
    matches = interests.match_careers(store_module.Store(tmp_path / "s.sqlite"), [Area.SOCIAL])
    assert titles(matches) == [f"Career {n:02}" for n in range(10)]


@pytest.mark.parametrize(
    "most, expected",
    [
        (Education.NONE, []),
        (Education.HIGH_SCHOOL, ["Kite welders"]),
        (Education.BACHELOR, ["Cloud shepherds", "Kite welders"]),
    ],
)
def test_ac_guide_2_2_respects_most_education(store, most, expected):
    assert sorted(titles(interests.match_careers(store, [Area.INVESTIGATIVE], most))) == expected


def test_ac_guide_2_3_requires_an_interest_area(store):
    with pytest.raises(interests.NoInterestAreaError, match="at least one"):
        interests.match_careers(store, [])
    with pytest.raises(ValueError, match="up to 3"):
        interests.match_careers(store, list(Area)[:4])


def test_ac_guide_2_4_same_choices_same_list(store):
    first = interests.match_careers(store, [Area.ARTISTIC, Area.SOCIAL])
    assert first == interests.match_careers(store, [Area.SOCIAL, Area.ARTISTIC])


def test_br_guide_6_average_and_tie_order(store):
    """BR-GUIDE-6"""
    assert [a.value for a in Area] == [
        "Realistic",
        "Investigative",
        "Artistic",
        "Social",
        "Enterprising",
        "Conventional",
    ]
    matches = interests.match_careers(store, [Area.INVESTIGATIVE])
    assert [(m.career.title, m.strength) for m in matches[:2]] == [("Cloud shepherds", 6), ("Moon gardeners", 6)]
    assert interests.match_careers(store, [Area.REALISTIC, Area.SOCIAL])[0].strength == 4


def test_br_guide_7_pay_has_its_year(store):
    """BR-GUIDE-7"""
    assert store.careers["cloud-shepherds"].pay_label == "$93,600 a year (national median, 2025)"
    assert store.careers["moon-gardeners"].pay_label == "$239,200 or more a year (2025)"


def test_careers_without_ratings_can_still_be_found(store, search):
    assert "map-singers" in store.careers and "map-singers" not in store.ratings


def test_search_combines_keyword_and_meaning(search):
    for method in ("keyword", "meaning", "combined"):
        assert search.find("kite welders pay", method=method)[0].id == "ooh:kite-welders:pay:1"
    assert search.find("the of and", method="keyword") == []
    assert search.find('"clouds" OR (NEAR', method="keyword")  # search operators are only words


def test_fusion_prefers_items_high_in_both():
    assert search_module._fuse([[1, 2, 3], [2, 4, 1]])[0] == 2


def test_missing_or_unknown_snapshot(tmp_path, monkeypatch, snapshot_path):
    with pytest.raises(store_module.SnapshotError, match="missing"):
        store_module.Store(tmp_path / "none.sqlite")
    (tmp_path / "bad.sqlite").write_text("not a database, just text that is long enough to be read as one")
    with pytest.raises(store_module.SnapshotError, match="can't be read"):
        store_module.Store(tmp_path / "bad.sqlite")
    monkeypatch.setattr(store_module, "SCHEMA_VERSION", 99)
    with pytest.raises(store_module.SnapshotError, match="unknown version"):
        store_module.Store(snapshot_path)


@pytest.mark.parametrize(
    "change, says",
    [
        (dict(careers=[]), "No careers"),
        (dict(ratings={}), "No interest ratings"),
        (dict(sections=[]), "No passages"),
        (dict(ratings={"kite-welders": {Area.SOCIAL: 3}}), "all six"),
        (dict(career_majors=[("kite-welders", "00.0000")]), "breaks a rule"),
        (dict(ratings={"kite-welders": dict.fromkeys(Area, 8)}), "breaks a rule"),
    ],
)
def test_build_refuses_broken_data(change, says, tmp_path):
    path = tmp_path / "s.sqlite"
    with pytest.raises(snapshot.BuildError, match=says):
        snapshot.write_snapshot(make_data(**change), path, lambda ts: [fake_embed(t) for t in ts])
    assert not path.exists()


def test_build_needs_a_pay_year(tmp_path):
    broken = [dataclasses.replace(c, pay_year=None) for c in make_data().careers]
    with pytest.raises(snapshot.BuildError):
        snapshot.write_snapshot(make_data(careers=broken), tmp_path / "s", lambda ts: [fake_embed(t) for t in ts])


def test_passages_are_40_to_300_words_and_keep_every_word():
    paragraphs = [f"Paragraph {n} " + "word " * 30 + "ends." for n in range(9)] + ["Long. " + "It goes on here. " * 200]
    passages = snapshot.split_passages(paragraphs)
    assert all(40 <= len(p.split()) <= 300 for p in passages)
    assert " ".join(passages).split() == " ".join(paragraphs).split()
    assert snapshot.split_passages(["Too short."]) == ["Too short."]


def test_reads_interest_ratings(tmp_path):
    head = "O*NET-SOC Code,Title,Element ID,Element Name,Scale ID,Scale Name,Data Value,Date,Domain Source\n"
    rows = [f"10-0001.0{d},T,x,{a.value},OI,s,{d + 2},d,s" for d in (0, 1) for a in Area]
    rows += ["10-0001.00,T,x,First Interest High-Point,IH,s,5,d,s", "10-0002.00,T,x,Social,OI,s,5,d,s"]
    (tmp_path / "i.csv").write_text(head + "\n".join(rows))
    by_soc = sources.read_interest_ratings(tmp_path / "i.csv")
    assert by_soc == {"10-0001": dict.fromkeys(Area, 2.5)}
    assert set(sources.ratings_for(make_data().careers, by_soc)) == {"cloud-shepherds"}


def test_reads_majors_and_skips_retired_and_non_college_codes(tmp_path):
    rows = [
        '="01","01.0101","New",no,"Farming.","A  program.","",',
        '="01","01.0309","Moved from",no,"Old.","Moved from 01.0309 to 01.1004","",',
        '="01","01.1004","Moved to",no,"Wine.","A wine program.","",',
        '="01","01.10","New",no,"Family.","Text","",',
        '="60","60.0101","New",no,"Residency.","A residency.","",',
        '="01","01.9","Deleted",no,"Gone.","Deleted","",',
    ]
    path = tmp_path / "c.csv"
    path.write_text(
        '"CIPFamily","CIPCode","Action","TextChange","CIPTitle","CIPDefinition","CrossReferences","Examples"\n'
        + "\n".join(r.replace('="', '="', 1) for r in rows)
    )
    assert [(m.cip_code, m.title, m.definition) for m in sources.read_majors(path)] == [
        ("01.0101", "Farming", "A program."),
        ("01.1004", "Wine", "A wine program."),
    ]


def test_reads_crosswalk(tmp_path):
    import openpyxl

    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "CIP-SOC"
    for row in [
        ("CIP2020Code", "t", "SOC2018Code", "t"),
        ("99.0001", "Cloud", "10-0001", "x"),
        ("99.0002", "Moon", "99-9999", "NO MATCH"),
    ]:
        sheet.append(row)
    book.save(tmp_path / "x.xlsx")
    related = sources.read_crosswalk(tmp_path / "x.xlsx")
    assert related == {"10-0001": {"99.0001"}}
    data = make_data()
    assert sources.career_majors(data.careers, related, data.majors) == [("cloud-shepherds", "99.0001")]
