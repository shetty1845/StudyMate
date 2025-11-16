from transformers import MarianMTModel, MarianTokenizer
import torch

class ContentTranslator:
    def __init__(self):
        """Initialize the content translator with multiple language models"""
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.models = {}
        self.tokenizers = {}
        
        # Language pair models for translation
        # Format: source_lang -> target_lang -> model_name
        self.model_map = {
            'en': {
                'hi': 'Helsinki-NLP/opus-mt-en-hi',
                'te': 'Helsinki-NLP/opus-mt-en-dr',  # Dravidian (includes Telugu)
                'mr': 'Helsinki-NLP/opus-mt-en-mr',
                'kn': 'Helsinki-NLP/opus-mt-en-dr'   # Dravidian (includes Kannada)
            }
        }
        
        print(f"Content Translator initialized on {self.device}")
    
    def _load_model(self, model_name):
        """Lazy load translation model"""
        if model_name not in self.models:
            print(f"Loading translation model: {model_name}...")
            try:
                self.tokenizers[model_name] = MarianTokenizer.from_pretrained(model_name)
                self.models[model_name] = MarianMTModel.from_pretrained(model_name).to(self.device)
                print(f"Model {model_name} loaded successfully")
            except Exception as e:
                print(f"Error loading model {model_name}: {e}")
                return None
        return self.models.get(model_name), self.tokenizers.get(model_name)
    
    def translate_text(self, text, target_lang='en', source_lang='en'):
        """
        Translate text to target language
        
        Args:
            text: Text to translate
            target_lang: Target language code (hi, te, mr, kn, en)
            source_lang: Source language code (default: en)
            
        Returns:
            Translated text
        """
        # If target is English or same as source, return original
        if target_lang == 'en' or target_lang == source_lang:
            return text
        
        # Get model name for this language pair
        if source_lang not in self.model_map or target_lang not in self.model_map[source_lang]:
            print(f"Translation from {source_lang} to {target_lang} not supported")
            return text
        
        model_name = self.model_map[source_lang][target_lang]
        model, tokenizer = self._load_model(model_name)
        
        if model is None or tokenizer is None:
            return text
        
        try:
            # Split text into chunks (max 512 tokens)
            chunks = self._split_text(text, max_length=400)
            translated_chunks = []
            
            for chunk in chunks:
                # Tokenize
                inputs = tokenizer(chunk, return_tensors="pt", padding=True, truncation=True, max_length=512)
                inputs = {k: v.to(self.device) for k, v in inputs.items()}
                
                # Translate
                with torch.no_grad():
                    outputs = model.generate(**inputs, max_length=512)
                
                # Decode
                translated = tokenizer.decode(outputs[0], skip_special_tokens=True)
                translated_chunks.append(translated)
            
            return ' '.join(translated_chunks)
            
        except Exception as e:
            print(f"Translation error: {e}")
            return text
    
    def _split_text(self, text, max_length=400):
        """Split text into chunks by sentences"""
        sentences = text.replace('!', '.').replace('?', '.').split('.')
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
                
            if len(current_chunk) + len(sentence) < max_length:
                current_chunk += sentence + ". "
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + ". "
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks if chunks else [text]
