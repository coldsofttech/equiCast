from equicast.market._models import CompanyProfile, Officer


def test_company_profile_defaults() -> None:
    profile = CompanyProfile()
    for field in (
        "description",
        "sector",
        "industry",
        "website",
        "address",
        "country",
        "region",
        "first_trade_date",
    ):
        assert getattr(profile, field) == ""
    assert profile.employees is None
    assert profile.ceos == ()


def test_company_profile_holds_officers() -> None:
    ceos = (Officer("Jane Doe", "CEO"), Officer("John Roe", "Co-CEO"))
    profile = CompanyProfile(employees=100, ceos=ceos)
    assert profile.ceos == ceos
    assert profile.employees == 100
