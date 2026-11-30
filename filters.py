from model import Property, get_criteria

# FUNCTIONS TO FILTER PROPERTIES BASED ON CRITERIA
def matches(prop: Property, criteria: dict) -> bool:
    max_price = criteria.get("max_price")
    min_beds = criteria.get("min_bedrooms")
    locations = criteria.get("locations") or []

    if max_price is not None:
        if prop.price is None or prop.price > max_price:
            return False

    if min_beds is not None:
        if prop.bedrooms is None or prop.bedrooms < min_beds:
            return False

    if locations:
        haystack = f"{prop.location or ''} {prop.title or ''} {prop.url}".lower()
        if not any(loc.lower() in haystack for loc in locations):
            return False

    return True


def filter_properties(props: list[Property]) -> list[Property]:
    criteria = get_criteria()
    return [p for p in props if matches(p, criteria)]