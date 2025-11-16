from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
import json
import re

class QuizGenerator:
    def __init__(self):
        """Initialize the quiz generator"""
        print("Initializing Quiz Generator...")
        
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
        
        print(f"Quiz Generator loaded on {self.device}")
    
    def generate_quiz(self, text_chunks, num_questions=5):
        """
        Generate multiple choice quiz from text chunks
        
        Args:
            text_chunks: List of text chunks from PDF
            num_questions: Number of questions to generate
            
        Returns:
            List of quiz questions with options and correct answers
        """
        # Take relevant chunks (limit to avoid token overflow)
        combined_text = " ".join(text_chunks[:10])[:2000]
        
        quiz_questions = []
        
        # Generate questions one by one for better quality
        for i in range(num_questions):
            question_data = self._generate_single_question(combined_text, i + 1)
            if question_data:
                quiz_questions.append(question_data)
        
        return quiz_questions
    
    def _generate_single_question(self, context, question_num):
        """Generate a single multiple choice question"""
        
        prompt = f"""Based on the following text, create a multiple choice question to test understanding.

Text:
{context}

Create question number {question_num}. Format your response EXACTLY as:
QUESTION: [Your question here]
A) [First option]
B) [Second option]
C) [Third option]
D) [Fourth option]
CORRECT: [A/B/C/D]

Question:"""
        
        # Format as chat
        chat = [
            {"role": "user", "content": prompt}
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
            max_length=2048
        )
        
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        try:
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=300,
                    temperature=0.8,
                    top_p=0.9,
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id,
                    eos_token_id=self.tokenizer.eos_token_id
                )
            
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Extract the generated question
            if "Question:" in response:
                generated = response.split("Question:")[-1].strip()
            else:
                generated = response.split(prompt)[-1].strip()
            
            # Parse the response
            question_data = self._parse_question(generated)
            
            return question_data
            
        except Exception as e:
            print(f"Error generating question: {e}")
            return None
    
    def _parse_question(self, text):
        """Parse the generated text into structured question data"""
        try:
            # Extract question
            question_match = re.search(r'QUESTION:\s*(.+?)(?=A\))', text, re.DOTALL)
            if not question_match:
                # Fallback: try to find question before options
                question_match = re.search(r'^(.+?)(?=A\))', text, re.DOTALL)
            
            if not question_match:
                return self._generate_fallback_question()
            
            question = question_match.group(1).strip()
            
            # Extract options
            options = []
            for letter in ['A', 'B', 'C', 'D']:
                if letter == 'D':
                    pattern = rf'{letter}\)\s*(.+?)(?=CORRECT:|$)'
                else:
                    next_letter = chr(ord(letter) + 1)
                    pattern = rf'{letter}\)\s*(.+?)(?={next_letter}\))'
                
                option_match = re.search(pattern, text, re.DOTALL)
                if option_match:
                    options.append(option_match.group(1).strip())
                else:
                    options.append(f"Option {letter}")
            
            # Extract correct answer
            correct_match = re.search(r'CORRECT:\s*([A-D])', text, re.IGNORECASE)
            if correct_match:
                correct_letter = correct_match.group(1).upper()
                correct_index = ord(correct_letter) - ord('A')
            else:
                correct_index = 0  # Default to A if not found
            
            return {
                'question': question,
                'options': options,
                'correct_answer': correct_index
            }
            
        except Exception as e:
            print(f"Error parsing question: {e}")
            return self._generate_fallback_question()
    
    def _generate_fallback_question(self):
        """Generate a fallback question if parsing fails"""
        return {
            'question': "What is the main topic discussed in the document?",
            'options': [
                "Educational content",
                "Scientific research",
                "Historical events",
                "Technical documentation"
            ],
            'correct_answer': 0
        }
