from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.utils import ensure_cv_upload
from app.llm.chains import parse_chain
from app.llm.cv_extractor import extract_text
from app.llm.provider import build_chat_model
from app.models.master_cv import MasterCV
from app.models.user import User
from app.repositories.master_cv_repo import MasterCVRepository
from app.schemas.llm_schema import LLMProvider, ParsedCV


class MasterCVService:
    @staticmethod
    async def get(user: User, session: AsyncSession) -> MasterCV:
        master_cv = await MasterCVRepository.get_by_user(user.id, session)
        if not master_cv:
            raise HTTPException(
                detail="No master CV uploaded yet",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return master_cv

    @staticmethod
    async def upload(
        file: UploadFile,
        llm: tuple[LLMProvider, str],
        user: User,
        session: AsyncSession,
    ) -> MasterCV:
        ext = ensure_cv_upload(file)
        data = await file.read()
        raw_text = extract_text(data, ext)

        provider, api_key = llm
        model = build_chat_model(provider, api_key, temperature=0.0)
        try:
            parsed: ParsedCV = await parse_chain(model).ainvoke({"raw_text": raw_text})
        except Exception as exc:  # noqa: BLE001 - surface provider errors as 502
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"CV parsing failed: {exc}",
            ) from exc

        if not parsed.full_name:
            parsed.full_name = user.full_name

        return await MasterCVRepository.upsert(
            user_id=user.id,
            source_filename=file.filename or f"master_cv{ext}",
            raw_text=raw_text,
            parsed=parsed.model_dump(),
            session=session,
        )
