import uvicorn

if __name__ == "__main__":
    print("Starting Indic Parler-TTS API server...")
    print("The model will take a few minutes to load initially...")
    
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
    
    print("API server stopped.")