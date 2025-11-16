from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
import random

class ChatbotAssistant:
    def __init__(self):
        """Initialize the chatbot assistant"""
        print("Initializing Chatbot Assistant...")
        
        model_name = "ibm-granite/granite-3.3-2b-instruct"
        
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        self.model = AutoModelForCausalLM.from_pretrained(
            model_name,
            device_map="auto" if torch.cuda.is_available() else None,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            low_cpu_mem_usage=True
        )
        
        if not torch.cuda.is_available():
            self.model = self.model.to(self.device)
        
        print(f"Chatbot Assistant loaded on {self.device}")
    
    def generate_response(self, user_message, context=None, mode="guide"):
        """Generate chatbot response"""
        try:
            # Create appropriate prompt based on mode
            if mode == "guide":
                system_prompt = """You are StudyMate Assistant, a helpful AI tutor. Guide users on how to use the application concisely.
The app features: upload PDFs, ask questions, generate summaries, take quizzes, and translate to 5 languages.
Keep responses friendly and under 3 sentences."""
            else:
                system_prompt = "You are a helpful AI assistant for students. Answer clearly and concisely."
            
            # Build prompt
            if context:
                full_prompt = f"""{system_prompt}

Context: {context}

User Question: {user_message}

Assistant Response:"""
            else:
                full_prompt = f"""{system_prompt}

User Question: {user_message}

Assistant Response:"""
            
            # Format as chat
            chat = [
                {"role": "user", "content": full_prompt}
            ]
            
            formatted_prompt = self.tokenizer.apply_chat_template(
                chat,
                tokenize=False,
                add_generation_prompt=True
            )
            
            # Tokenize
            inputs = self.tokenizer(
                formatted_prompt,
                return_tensors="pt",
                truncation=True,
                max_length=1024
            )
            
            # Move to device
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # Generate
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=150,
                    temperature=0.7,
                    top_p=0.9,
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id,
                    eos_token_id=self.tokenizer.eos_token_id
                )
            
            # Decode
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Extract answer
            if "Assistant Response:" in response:
                answer = response.split("Assistant Response:")[-1].strip()
            else:
                answer = response.split(full_prompt)[-1].strip()
            
            # Clean up
            if not answer or len(answer) < 10:
                answer = self._get_fallback_response(user_message)
            
            return answer
            
        except Exception as e:
            print(f"Chatbot error: {str(e)}")
            return self._get_fallback_response(user_message)
    
    def generate_suggested_questions(self, content):
        """Generate suggested questions from content"""
        try:
            # Limit content length
            limited_content = content[:800]
            
            prompt = f"""Based on this text, generate 3 relevant questions a student might ask. List only the questions, one per line.

Text: {limited_content}

Questions:
1."""
            
            chat = [{"role": "user", "content": prompt}]
            
            formatted_prompt = self.tokenizer.apply_chat_template(
                chat,
                tokenize=False,
                add_generation_prompt=True
            )
            
            inputs = self.tokenizer(
                formatted_prompt,
                return_tensors="pt",
                truncation=True,
                max_length=1024
            )
            
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=200,
                    temperature=0.8,
                    top_p=0.9,
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id
                )
            
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Extract questions
            if "Questions:" in response:
                questions_text = response.split("Questions:")[-1]
            else:
                questions_text = response.split(prompt)[-1]
            
            # Parse questions
            questions = []
            lines = questions_text.strip().split('\n')
            
            for line in lines[:5]:  # Max 5 questions
                line = line.strip()
                # Remove numbering
                line = line.lstrip('123456789.)- ')
                if line and len(line) > 10 and '?' in line:
                    questions.append(line)
            
            # Fallback if no questions generated
            if not questions:
                questions = self._get_default_questions()
            
            return questions[:3]  # Return max 3
            
        except Exception as e:
            print(f"Error generating suggested questions: {str(e)}")
            return self._get_default_questions()
    
    def _get_fallback_response(self, user_message):
        """Get fallback response based on keywords"""
        message_lower = user_message.lower()
        
        if any(word in message_lower for word in ['upload', 'pdf', 'file']):
            return "To upload PDFs, click 'Select Files' in the upload section, choose your study materials, then click 'Upload & Process'. You can upload multiple PDFs at once!"
        
        elif any(word in message_lower for word in ['question', 'ask', 'answer']):
            return "After uploading your PDFs, go to 'Ask Questions' section. Type your question in the text box and click 'Ask Question' to get instant answers from your study materials!"
        
        elif any(word in message_lower for word in ['summary', 'summarize']):
            return "To summarize your documents, choose 'Summarize Document' from the features menu. Select your preferred summary type (concise, detailed, or bullet points) and click 'Generate Summary'!"
        
        elif any(word in message_lower for word in ['quiz', 'test', 'practice']):
            return "Generate quizzes by selecting 'Generate Quiz' from the features. Choose the number of questions (5, 10, or 15) and click 'Generate Quiz' to test your knowledge!"
        
        elif any(word in message_lower for word in ['language', 'translate']):
            return "Use the language selector at the top-right corner to switch between English, Hindi, Telugu, Marathi, and Kannada. Your answers will be automatically translated!"
        
        else:
            return "I'm here to help you use StudyMate! You can upload PDFs, ask questions, generate summaries, take quizzes, and translate content. What would you like to do?"
    
    def _get_default_questions(self):
        """Get default suggested questions"""
        return [
            "What is the main topic of this document?",
            "Can you explain the key concepts covered?",
            "What are the important points to remember?"
        ]
