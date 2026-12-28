from finder import blockers, location_group, parse_simplify


def test_locations():
    assert location_group(["San Francisco, CA"]) == "Bay Area"
    assert location_group(["Remote in USA"]) == "Remote"
    assert location_group(["Irvine, CA"]) == "Other California"
    assert location_group(["Austin, TX"]) == "Out of state, housing not stated"
    assert location_group(["Austin, TX"], "We offer corporate housing.").endswith("mentioned")
    assert location_group(["Toronto, ON, Canada"]) is None
    assert location_group(["Toronto, ON, CA"]) is None


def test_blockers():
    assert blockers("Data Intern (Spring 2027)", "")
    assert blockers("PhD Data Science Intern", "")
    assert blockers("Data Intern", "You are a rising junior or senior.")
    assert blockers("Data Intern", "Graduating between December 2027 and June 2028.")
    assert not blockers("Data Intern", "Graduating between 2028 and 2030.")
    assert not blockers("Data Intern", "Open to students pursuing a bachelor's degree.")


def test_simplify_filters_terms_and_degrees():
    base = {"active": True, "is_visible": True, "terms": ["Summer 2027"], "date_posted": 0,
            "title": "Data Intern", "locations": ["Remote"], "degrees": ["Bachelor's"]}
    items = [base, {**base, "degrees": ["PhD"]}, {**base, "terms": ["Fall 2026"]},
             {**base, "active": False}]
    assert len(parse_simplify(items)) == 1
