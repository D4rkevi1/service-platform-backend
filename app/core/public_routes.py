PUBLIC_ROUTES = [
    ("GET", "/health"),

    # 🔐 AUTH
    ("POST", "/api/v1/auth/login"),
    ("POST", "/api/v1/auth/refresh"),
    ("GET", "/api/v1/auth/oauth/google/url"),
    ("POST", "/api/v1/auth/oauth/google/callback"),
    ("GET", "/api/v1/auth/oauth/google/callback"),
    ("GET", "/api/v1/auth/oauth/microsoft/url"),
    ("POST", "/api/v1/auth/oauth/microsoft/callback"),
    ("GET", "/api/v1/auth/oauth/microsoft/callback"),

    # 👤 USERS
    ("POST", "/api/v1/users/"),  # registro

    # 🔁 RECOVERY
    ("POST", "/api/v1/users/forgot-password"),
    ("POST", "/api/v1/users/reset-password"),
    ("GET", "/api/v1/users/confirm-email"),
    ("POST", "/api/v1/users/resend-verification"),
]

PUBLIC_PREFIXES = [
    "/docs",
    "/openapi.json",
    "/api/v1/auth/oauth/",
]
