
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter


# Membuat koneksi ke layanan pencarian alamat
geolocator = Nominatim(
    user_agent="MultiRouteNavigationApp"
)

# Membatasi permintaan agar tidak terlalu cepat
geocode = RateLimiter(
    geolocator.geocode,
    min_delay_seconds=1
)


def search_location(address):

    # Mencari alamat
    location = geocode(
        address,
        country_codes="id"
    )

    # Jika alamat tidak ditemukan
    if location is None:
        return None

    # Mengambil koordinat
    result = {
        "address": location.address,
        "latitude": location.latitude,
        "longitude": location.longitude
    }

    return result
