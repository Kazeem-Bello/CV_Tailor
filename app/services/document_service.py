import io
import html

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.utils import save_bytes
from app.models.document import Document
from app.models.user import User
from app.repositories.cover_letter_repo import CoverLetterRepository
from app.repositories.cv_analysis_repo import CVAnalysisRepository
from app.schemas.document_schema import DocumentFormat, DocumentGenerateIn, DocumentKind
from app.repositories.document_repo import DocumentRepository
from app.services.application_service import ApplicationService


class DocumentService:
    @staticmethod
    async def list_for_application(
        application_id: int, user: User, session: AsyncSession
    ) -> list[Document]:
        await ApplicationService.get_owned(application_id, user, session)
        return await DocumentRepository.list_for_application(application_id, session)

    @staticmethod
    async def generate(
        application_id: int,
        data: DocumentGenerateIn,
        user: User,
        session: AsyncSession,
    ) -> Document:
        application = await ApplicationService.get_owned(application_id, user, session)

        if data.kind is DocumentKind.cv:
            analysis = await CVAnalysisRepository.get_by_application(
                application_id, session
            )
            if not analysis:
                raise HTTPException(
                    detail="Analyse the application before exporting the CV.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            title = f"{user.full_name} - CV"
            docx_builder = lambda: _cv_docx(user.full_name, analysis.adapted_cv)  # noqa: E731
            html_builder = lambda: _cv_html(user.full_name, analysis.adapted_cv)  # noqa: E731
        else:
            letter = await CoverLetterRepository.get_by_application(
                application_id, session
            )
            if not letter:
                raise HTTPException(
                    detail="Generate the cover letter before exporting it.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            title = f"{user.full_name} - Cover letter"
            docx_builder = lambda: _letter_docx(letter.body)  # noqa: E731
            html_builder = lambda: _letter_html(user.full_name, letter.body)  # noqa: E731

        if data.fmt is DocumentFormat.docx:
            payload = docx_builder()
        else:
            payload = _html_to_pdf(html_builder(), title)

        _, url = save_bytes(
            payload,
            sub_dir=f"documents/{application_id}",
            filename=f"{data.kind.value}.{data.fmt.value}",
        )
        return await DocumentRepository.upsert(
            application_id, data.kind, data.fmt, url, session
        )


# ---------------------------------------------------------------------------
# DOCX builders
# ---------------------------------------------------------------------------
def _cv_docx(name: str, cv: dict) -> bytes:
    from docx import Document as DocxDocument

    doc = DocxDocument()
    doc.add_heading(name, level=0)
    if cv.get("headline"):
        doc.add_paragraph(cv["headline"])
    if cv.get("summary"):
        doc.add_heading("Summary", level=1)
        doc.add_paragraph(cv["summary"])

    if cv.get("roles"):
        doc.add_heading("Experience", level=1)
        for role in cv["roles"]:
            header = " - ".join(
                p for p in [role.get("title"), role.get("organisation")] if p
            )
            dates = " - ".join(p for p in [role.get("start"), role.get("end")] if p)
            doc.add_heading(f"{header} ({dates})" if dates else header, level=2)
            for bullet in role.get("bullets", []):
                doc.add_paragraph(bullet, style="List Bullet")

    if cv.get("projects"):
        doc.add_heading("Projects", level=1)
        for project in cv["projects"]:
            doc.add_heading(project.get("name", ""), level=2)
            if project.get("description"):
                doc.add_paragraph(project["description"])
            for bullet in project.get("bullets", []):
                doc.add_paragraph(bullet, style="List Bullet")

    if cv.get("education"):
        doc.add_heading("Education", level=1)
        for edu in cv["education"]:
            line = " - ".join(
                p
                for p in [
                    edu.get("qualification"),
                    edu.get("institution"),
                    edu.get("year"),
                ]
                if p
            )
            doc.add_paragraph(line)

    if cv.get("skills"):
        doc.add_heading("Skills", level=1)
        doc.add_paragraph(", ".join(cv["skills"]))

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def _letter_docx(body: str) -> bytes:
    from docx import Document as DocxDocument

    doc = DocxDocument()
    for para in body.split("\n\n"):
        doc.add_paragraph(para.strip())
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


# ---------------------------------------------------------------------------
# HTML builders (rendered to PDF by WeasyPrint)
# ---------------------------------------------------------------------------
_PAGE_CSS = """
<style>
  body { font-family: Georgia, 'Times New Roman', serif; color: #1a1a1a; line-height: 1.5;
         margin: 2.5cm; font-size: 11pt; }
  h1 { font-size: 20pt; margin: 0 0 2pt; }
  h2 { font-size: 13pt; border-bottom: 1px solid #999; margin: 16pt 0 6pt; }
  h3 { font-size: 11pt; margin: 10pt 0 2pt; }
  .headline { color: #555; margin-bottom: 12pt; }
  ul { margin: 4pt 0 8pt 18pt; } p { margin: 4pt 0; }
</style>
"""


def _esc(value: str) -> str:
    return html.escape(value or "")


def _cv_html(name: str, cv: dict) -> str:
    parts = [_PAGE_CSS, f"<h1>{_esc(name)}</h1>"]
    if cv.get("headline"):
        parts.append(f'<div class="headline">{_esc(cv["headline"])}</div>')
    if cv.get("summary"):
        parts.append(f"<h2>Summary</h2><p>{_esc(cv['summary'])}</p>")

    if cv.get("roles"):
        parts.append("<h2>Experience</h2>")
        for role in cv["roles"]:
            header = " &ndash; ".join(
                _esc(p) for p in [role.get("title"), role.get("organisation")] if p
            )
            dates = " &ndash; ".join(
                _esc(p) for p in [role.get("start"), role.get("end")] if p
            )
            parts.append(f"<h3>{header}{f' ({dates})' if dates else ''}</h3>")
            bullets = "".join(f"<li>{_esc(b)}</li>" for b in role.get("bullets", []))
            if bullets:
                parts.append(f"<ul>{bullets}</ul>")

    if cv.get("projects"):
        parts.append("<h2>Projects</h2>")
        for project in cv["projects"]:
            parts.append(f"<h3>{_esc(project.get('name', ''))}</h3>")
            if project.get("description"):
                parts.append(f"<p>{_esc(project['description'])}</p>")
            bullets = "".join(f"<li>{_esc(b)}</li>" for b in project.get("bullets", []))
            if bullets:
                parts.append(f"<ul>{bullets}</ul>")

    if cv.get("education"):
        parts.append("<h2>Education</h2>")
        for edu in cv["education"]:
            line = " &ndash; ".join(
                _esc(p)
                for p in [
                    edu.get("qualification"),
                    edu.get("institution"),
                    edu.get("year"),
                ]
                if p
            )
            parts.append(f"<p>{line}</p>")

    if cv.get("skills"):
        parts.append(f"<h2>Skills</h2><p>{_esc(', '.join(cv['skills']))}</p>")

    return "".join(parts)


def _letter_html(name: str, body: str) -> str:
    paragraphs = "".join(
        f"<p>{_esc(p.strip())}</p>" for p in body.split("\n\n") if p.strip()
    )
    return f"{_PAGE_CSS}<h1>{_esc(name)}</h1>{paragraphs}"


def _html_to_pdf(document_html: str, title: str) -> bytes:
    try:
        from weasyprint import HTML
    except Exception as exc:  # noqa: BLE001 - missing system libs
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=(
                "PDF export is unavailable: WeasyPrint could not load its system "
                f"libraries ({exc}). Export .docx instead or install pango/cairo."
            ),
        ) from exc

    return HTML(string=f"<title>{html.escape(title)}</title>{document_html}").write_pdf()
