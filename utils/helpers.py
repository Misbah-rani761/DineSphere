
def format_rating(rating):
    """Format restaurant rating."""
    if rating is None:
        return "Not rated"

    return f"{rating:.1f}/5"


def format_price(price_range):
    """Format restaurant budget."""
    if not price_range:
        return "Price not available"

    return price_range


def validate_coordinates(latitude, longitude):
    """Check whether map coordinates are valid."""
    if latitude is None or longitude is None:
        return False

    return (
        -90 <= latitude <= 90
        and -180 <= longitude <= 180
    )


def clean_text(value):
    """Remove unnecessary spaces from text."""
    if value is None:
        return ""

    return str(value).strip()
