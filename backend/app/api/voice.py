import openai
from fastapi import APIRouter, UploadFile, File
from fastapi.responses import StreamingResponse

from app.config import settings
from app.models.api import TranscribeResponse, TTSSRequest

router = APIRouter()

openai.api_key = settings.openai_api_key


@router.post("/voice/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(file: UploadFile = File(...)):
    transcript = openai.audio.transcriptions.create(
        model="whisper-1",
        file=file.file,
    )
    return TranscribeResponse(text=transcript.text)


@router.post("/voice/speak")
async def text_to_speech(request: TTSSRequest):
    response = openai.audio.speech.create(
        model="tts-1",
        voice=request.voice,
        input=request.text,
    )

    async def audio_stream():
        for chunk in response.iter_bytes():
            yield chunk

    return StreamingResponse(
        audio_stream(),
        media_type="audio/mpeg",
        headers={"X-Playback-Speed": request.speed},
    )
