from app.audit.audit_service import AuditService


def test_audit_log_omits_full_text(tmp_path):
    db = tmp_path / "audit.sqlite3"
    service = AuditService(db)
    service.init_db()
    service.log("doc", "EVENT", {"full_text": "hemligt", "finding_id": "f1"})
    events = service.list_for_document("doc")
    assert len(events) == 1
    assert "full_text" not in events[0]["details"]
    assert events[0]["details"]["finding_id"] == "f1"
