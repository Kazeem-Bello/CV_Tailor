from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.schemas.document_schema import DocumentFormat, DocumentKind


class DocumentRepository:
    @staticmethod
    async def list_for_application(
        application_id: int, session: AsyncSession
    ) -> list[Document]:
        result = await session.scalars(
            select(Document)
            .where(Document.application_id == application_id)
            .order_by(Document.created_at.desc())
        )
        return list(result.all())

    @staticmethod
    async def get(
        application_id: int,
        kind: DocumentKind,
        fmt: DocumentFormat,
        session: AsyncSession,
    ) -> Document | None:
        result = await session.scalars(
            select(Document).where(
                Document.application_id == application_id,
                Document.kind == kind,
                Document.fmt == fmt,
            )
        )
        return result.first()

    @staticmethod
    async def upsert(
        application_id: int,
        kind: DocumentKind,
        fmt: DocumentFormat,
        file_path: str,
        session: AsyncSession,
    ) -> Document:
        document = await DocumentRepository.get(application_id, kind, fmt, session)
        if document is None:
            document = Document(
                application_id=application_id, kind=kind, fmt=fmt, file_path=file_path
            )
            session.add(document)
        else:
            document.file_path = file_path
            session.add(document)
        await session.commit()
        await session.refresh(document)
        return document
