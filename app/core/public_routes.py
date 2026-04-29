PUBLIC_ROUTES = [
    ("GET", "/health"),

    # Auth
    ("POST", "/api/v1/auth/login"),
    ("POST", "/api/v1/auth/refresh"),
    ("GET", "/api/v1/auth/oauth/google/url"),
    ("POST", "/api/v1/auth/oauth/google/callback"),
    ("GET", "/api/v1/auth/oauth/google/callback"),
    ("GET", "/api/v1/auth/oauth/microsoft/url"),
    ("POST", "/api/v1/auth/oauth/microsoft/callback"),
    ("GET", "/api/v1/auth/oauth/microsoft/callback"),

    # Users
    ("POST", "/api/v1/users/"),

    # Recovery
    ("POST", "/api/v1/users/forgot-password"),
    ("POST", "/api/v1/users/reset-password"),
    ("POST", "/api/v1/users/resend-verification"),
    ("GET", "/api/v1/users/confirm-email"),
]

PUBLIC_PREFIXES = [
    "/docs",
    "/openapi.json",
    "/api/v1/auth/oauth/",
]
