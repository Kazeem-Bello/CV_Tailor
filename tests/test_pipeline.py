import io

from docx import Document as DocxDocument

DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

JD = """Junior Data Scientist - London
Fospha builds measurement for online retail. We want strong Python and SQL, evidence of
debugging unfamiliar code, and comfort owning a model end to end in production."""


def _docx_bytes() -> bytes:
    doc = DocxDocument()
    doc.add_heading("Kazeem Bello", level=0)
    doc.add_paragraph("Data scientist with Python, SQL and FastAPI experience.")
    doc.add_paragraph("Built SSIS data flows with conditional splits and error handling.")
    doc.add_paragraph("MSc Data Science, University of Poppleton, 2023.")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


async def _upload_cv(client):
    return await client.post(
        "/api/v1/master-cv",
        files={"file": ("cv.docx", _docx_bytes(), DOCX_TYPE)},
    )


async def test_master_cv_upload(auth_client):
    resp = await _upload_cv(auth_client)
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["parsed"]["full_name"] == "Kazeem Bello"
    assert "Python" in body["parsed"]["skills"]


async def test_full_tailoring_flow(auth_client):
    await _upload_cv(auth_client)

    created = await auth_client.post("/api/v1/applications", json={"job_description": JD})
    assert created.status_code == 201, created.text
    app_id = created.json()["id"]

    analysed = await auth_client.post(f"/api/v1/applications/{app_id}/analyse")
    assert analysed.status_code == 200, analysed.text
    analysis = analysed.json()
    assert len(analysis["dimensions"]) == 6
    assert analysis["total_score"] == sum(analysis["dimension_scores"].values())
    assert analysis["total_score"] == 15 + 15 + 7 + 13 + 12 + 12
    assert analysis["changes"] and analysis["flags"]

    gaps = (await auth_client.get(f"/api/v1/applications/{app_id}/gaps")).json()
    assert len(gaps) == 2
    blocked = [g for g in gaps if g["status"] == "interview_note"]
    assert len(blocked) == 1
    open_gap = next(g for g in gaps if g["status"] == "open")

    # projected score reflects the recoverable points from the open gap
    fresh = (await auth_client.get(f"/api/v1/applications/{app_id}/analysis")).json()
    assert fresh["projected_score"] == fresh["total_score"] + open_gap["score_impact"]

    answered = await auth_client.post(
        f"/api/v1/gaps/{open_gap['id']}/answer",
        json={"action": "submit", "answer": "Used SSIS at Lifestalia to build data flows."},
    )
    assert answered.status_code == 200, answered.text
    assert answered.json()["status"] == "answered"

    after = (await auth_client.get(f"/api/v1/applications/{app_id}/analysis")).json()
    assert after["projected_score"] == after["total_score"]  # nothing left open but blocked

    rebuilt = await auth_client.post(f"/api/v1/applications/{app_id}/rebuild")
    assert rebuilt.status_code == 200, rebuilt.text

    letter = await auth_client.post(f"/api/v1/applications/{app_id}/cover-letter")
    assert letter.status_code == 200, letter.text
    lbody = letter.json()
    assert lbody["word_count"] > 0
    assert any(c["label"] == "Under the word limit" for c in lbody["checks"])

    doc = await auth_client.post(
        f"/api/v1/applications/{app_id}/documents",
        json={"kind": "cv", "fmt": "docx"},
    )
    assert doc.status_code == 201, doc.text
    assert doc.json()["url"].startswith("/media/documents/")

    docs = (await auth_client.get(f"/api/v1/applications/{app_id}/documents")).json()
    assert len(docs) == 1

    await auth_client.patch(
        f"/api/v1/applications/{app_id}", json={"status": "interview"}
    )
    history = (await auth_client.get("/api/v1/history")).json()
    assert history["stats"]["applications"] == 1
    assert history["stats"]["interviews"] == 1
    assert history["insight"]["lowest_dimension"] == "Domain"


async def test_analyse_requires_master_cv(auth_client):
    created = await auth_client.post("/api/v1/applications", json={"job_description": JD})
    app_id = created.json()["id"]
    resp = await auth_client.post(f"/api/v1/applications/{app_id}/analyse")
    assert resp.status_code == 400


async def test_requires_auth(client):
    assert (await client.get("/api/v1/history")).status_code == 401
