def render_template(template: str, variables: dict) -> str:
    contenido = template

    for key, value in variables.items():
        contenido = contenido.replace(f"{{{{{key}}}}}", str(value))

    return contenido
