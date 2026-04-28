from app.modules.auditoria.model import Auditoria, HistoricoCambios


def guardar_auditoria(db, data: dict):
    registro = Auditoria(**data)

    db.add(registro)
    db.commit()
    db.refresh(registro)

    return registro


def guardar_historico(db, data: dict):
    registro = HistoricoCambios(**data)

    db.add(registro)
    db.commit()
    db.refresh(registro)

    return registro
