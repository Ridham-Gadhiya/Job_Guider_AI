id="companyscore1"
TOP_COMPANIES = [
    "google", "amazon", "microsoft", "meta", "apple"
]

def get_company_score(company_name):
    if not company_name:
        return 0

    company = company_name.lower()

    if any(top in company for top in TOP_COMPANIES):
        return 30

    if len(company) > 5:
        return 10

    return 5