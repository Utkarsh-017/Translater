import os, sys, sounddevice as sd, wavio, pyttsx3, numpy as np, re, time
from llama_cpp import Llama
from faster_whisper import WhisperModel

MDL_PATH = "models/Meta-Llama-3-8B-Instruct-Q4_K_M.gguf"

# WORD LIST PROMPTS (Non-conversational to prevent Prompt Bleed)
# HI_PROMPT = "हिंदी, अनुवाद, परीक्षण, वाक्य, शब्द, उच्चारण"
# EN_PROMPT = "English, translation, testing, vocabulary, pronunciation"

class AI_Engine:
    def __init__(self):
        print("Loading AI...")
        # Load models once
       # This will download the faster C++ medium model (only happens once)
        self.stt = WhisperModel("medium", device="cpu", compute_type="int8")
        self.llm = Llama(model_path=MDL_PATH, n_gpu_layers=20, n_ctx=2048, verbose=False)
        self.tts_engine = None # Init on demand

    def record(self, filename="rec.wav", duration=5):
        fs = 44100
        rec = sd.rec(int(duration * fs), samplerate=fs, channels=1)
        sd.wait()
        wavio.write(filename, rec, fs, sampwidth=2)
        return filename

    def transcribe(self, audio_file, force_hindi=False):
        lang = "hi" if force_hindi else "en"
        
        # vad_filter=True forces the AI to ignore silence, preventing hallucinations entirely!
        segments, _ = self.stt.transcribe(
            audio_file, 
            language=lang, 
            vad_filter=True, 
            vad_parameters=dict(min_silence_duration_ms=500)
        )
        text = "".join([segment.text for segment in segments]).strip()
        
        # Hallucination Filter
        bad = ["subtitle", "amara", "copyright"]
        if len(text) < 2 or any(x in text.lower() for x in bad): return None
        return text

    def translate(self, text, history, input_lang):
        # We pass the FULL history from the UI to Llama here
        
        if input_lang == "Hindi":
            task = f"Translate this Hindi text to English. Output ONLY the translation and nothing else: '{text}'"
        else:
            task = f"Translate this English text to Hindi (Devanagari). Output ONLY the translation and nothing else: '{text}'"
            
        history.append({"role": "user", "content": task})
        
        # ADDED: repeat_penalty to stop loops, and stop tokens to cut it off
        out = self.llm.create_chat_completion(
            messages=history, 
            max_tokens=128, 
            temperature=0.1,
            repeat_penalty=1.15, # Forces it to stop repeating words
            stop=["\n", "User:", "Assistant:"] # Forces it to shut up after one sentence
        )
        res = out['choices'][0]['message']['content'].strip()
        
        # Cleanup
        res = res.replace('"', '').replace("Translation:", "").strip()
        res = re.sub(r"\(.*?\)", "", res) 
        
        return res

    def speak(self, text, lang):
        try:
            eng = pyttsx3.init()
            voices = eng.getProperty('voices')
            
            target = None
            l = lang.lower()
            for v in voices:
                vn = v.name.lower()
                if l == "hindi" and ("hemant" in vn or "kalpana" in vn): target = v.id
                if l == "english" and ("david" in vn or "zira" in vn): target = v.id
            
            if target: eng.setProperty('voice', target)
            
            if l == "hindi":
                eng.setProperty('rate', 120) # Keep Kalpana at the slower, natural speed
            else:
                eng.setProperty('rate', 140)

            time.sleep(0.3) # Give Windows 300ms to safely wake up the audio driver
            eng.say(text)
            eng.runAndWait()
            del eng
        except: pass