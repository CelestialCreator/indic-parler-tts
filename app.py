from fastapi import FastAPI, HTTPException, Query, Response
from pydantic import BaseModel
from transformers import AutoTokenizer
from parler_tts import ParlerTTSForConditionalGeneration
import torch
import soundfile as sf
import numpy as np
import io
import base64
from typing import Optional
import uvicorn

app = FastAPI(title="Indic Parler-TTS API", 
              description="API for Indic Parler-TTS - a multilingual text-to-speech model supporting 21 Indic languages",
              version="1.0.0")

# Global variables to store model and tokenizers
model = None
tokenizer = None
description_tokenizer = None


class TTSRequest(BaseModel):
    prompt: str
    description: str = "A female speaker delivers a slightly expressive and animated speech with a moderate speed and pitch. The recording is of very high quality, with the speaker's voice sounding clear and very close up."
    language: Optional[str] = "auto"  # auto detection, or specific language





@app.on_event("startup")
def startup_event():
    global model, tokenizer, description_tokenizer
    print("Loading Indic Parler-TTS model...")
    
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    model = ParlerTTSForConditionalGeneration.from_pretrained("ai4bharat/indic-parler-tts").to(device)
    tokenizer = AutoTokenizer.from_pretrained("ai4bharat/indic-parler-tts")
    description_tokenizer = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path)
    
    print("Model loaded successfully!")


@app.post("/tts", summary="Generate speech from text")
async def generate_speech(request: TTSRequest):
    """
    Generate speech from text using Indic Parler-TTS model.
    
    - **prompt**: The text to convert to speech
    - **description**: A detailed description of how the speech should sound (optional)
    - **language**: Language code (optional, will auto-detect if not specified)
    """
    global model, tokenizer, description_tokenizer
    
    try:
        device = "cuda:0" if torch.cuda.is_available() else "cpu"
        
        # Tokenize description and prompt with padding
        description_inputs = description_tokenizer(request.description, return_tensors="pt", padding=True)
        prompt_inputs = tokenizer(request.prompt, return_tensors="pt", padding=True)
        
        # Move to device
        description_input_ids = description_inputs.input_ids.to(device)
        description_attention_mask = description_inputs.attention_mask.to(device)
        prompt_input_ids = prompt_inputs.input_ids.to(device)
        prompt_attention_mask = prompt_inputs.attention_mask.to(device)

        with torch.no_grad():
            generation = model.generate(
                input_ids=description_input_ids,
                attention_mask=description_attention_mask,
                prompt_input_ids=prompt_input_ids,
                prompt_attention_mask=prompt_attention_mask
            )

        # Extract audio from generation output like in the example
        audio_arr = generation.cpu().numpy().squeeze()

        # Create WAV bytes buffer
        buffer = io.BytesIO()
        sf.write(buffer, audio_arr, model.config.sampling_rate, format='WAV')
        wav_bytes = buffer.getvalue()
        
        # Return WAV file directly
        return Response(
            content=wav_bytes,
            media_type="audio/wav",
            headers={
                "Content-Disposition": "attachment; filename=generated_speech.wav"
            }
        )
        
    except Exception as e:
        import traceback
        traceback.print_exc()  # Print full traceback for debugging
        raise HTTPException(status_code=500, detail=f"Error generating speech: {str(e)}")


@app.get("/languages", summary="Get supported languages")
async def get_supported_languages():
    """
    Get all supported languages and their recommended voices
    """
    languages = {
        "Assamese": {
            "speakers": ["Amit", "Sita", "Poonam", "Rakesh"],
            "recommended": ["Amit", "Sita"]
        },
        "Bengali": {
            "speakers": ["Arjun", "Aditi", "Tapan", "Rashmi", "Arnav", "Riya"],
            "recommended": ["Arjun", "Aditi"]
        },
        "Bodo": {
            "speakers": ["Bikram", "Maya", "Kalpana"],
            "recommended": ["Bikram", "Maya"]
        },
        "Dogri": {
            "speakers": ["Karan"],
            "recommended": ["Karan"]
        },
        "English": {
            "speakers": ["Thoma", "Mary", "Swapna", "Dinesh", "Meera", "Jatin", "Aakash", "Sneha", "Kabir", "Tisha", "Chingkhei", "Thoiba", "Priya", "Tarun", "Gauri", "Nisha", "Raghav", "Kavya", "Ravi", "Vikas", "Riya"],
            "recommended": ["Thoma", "Mary"]
        },
        "Gujarati": {
            "speakers": ["Yash", "Neha"],
            "recommended": ["Yash", "Neha"]
        },
        "Hindi": {
            "speakers": ["Rohit", "Divya", "Aman", "Rani"],
            "recommended": ["Rohit", "Divya"]
        },
        "Kannada": {
            "speakers": ["Suresh", "Anu", "Chetan", "Vidya"],
            "recommended": ["Suresh", "Anu"]
        },
        "Konkani": {
            "speakers": []  # No specific speakers listed
        },
        "Maithili": {
            "speakers": []  # No specific speakers listed
        },
        "Malayalam": {
            "speakers": ["Anjali", "Anju", "Harish"],
            "recommended": ["Anjali", "Harish"]
        },
        "Manipuri": {
            "speakers": ["Laishram", "Ranjit"],
            "recommended": ["Laishram", "Ranjit"]
        },
        "Marathi": {
            "speakers": ["Sanjay", "Sunita", "Nikhil", "Radha", "Varun", "Isha"],
            "recommended": ["Sanjay", "Sunita"]
        },
        "Nepali": {
            "speakers": ["Amrita"],
            "recommended": ["Amrita"]
        },
        "Odia": {
            "speakers": ["Manas", "Debjani"],
            "recommended": ["Manas", "Debjani"]
        },
        "Sanskrit": {
            "speakers": ["Aryan"],
            "recommended": ["Aryan"]
        },
        "Santali": {
            "speakers": []  # No specific speakers listed
        },
        "Sindhi": {
            "speakers": []  # No specific speakers listed
        },
        "Tamil": {
            "speakers": ["Kavitha", "Jaya"],
            "recommended": ["Jaya"]
        },
        "Telugu": {
            "speakers": ["Prakash", "Lalitha", "Kiran"],
            "recommended": ["Prakash", "Lalitha"]
        },
        "Urdu": {
            "speakers": []  # No specific speakers listed
        }
    }
    
    return languages


@app.get("/", summary="API Health Check")
async def read_root():
    return {"message": "Welcome to Indic Parler-TTS API", "status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)