from app.modules.auditoria import service


def test_registrar_auditoria_does_not_raise_when_repository_fails(monkeypatch):
    def fail_save(*args, **kwargs):
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(
        "app.modules.auditoria.repository.guardar_auditoria",
        fail_save,
    )

    result = service.registrar_auditoria(
        db=None,
        modulo="test",
        accion="TEST_ACTION",
    )

    assert result is None
