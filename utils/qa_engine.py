from transformers import AutoTokenizer, AutoModelForCausalLM
import torch

class QAEngine:
    def __init__(self):
        """Initialize the QA engine with IBM Granite model"""
        print("Loading IBM Granite 3.3 2B Instruct model...")
        
        model_name = "ibm-granite/granite-3.3-2b-instruct"
        
        # Load tokenizer and model
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        
        # Updated: Changed torch_dtype to dtype and removed device_map for CPU compatibility
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        self.model = AutoModelForCausalLM.from_pretrained(
            model_name,
            device_map="auto" if torch.cuda.is_available() else None,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            low_cpu_mem_usage=True
        )
        
        # Move model to device if not using device_map
        if not torch.cuda.is_available():
            self.model = self.model.to(self.device)
        
        print(f"Model loaded successfully on {self.device}")
    
    def generate_answer(self, question, context_chunks):
        """
        Generate answer using retrieved context
        
        Args:
            question: User's question
            context_chunks: List of relevant text chunks
            
        Returns:
            Generated answer
        """
        # Combine context chunks (use top 3 for better context)
        context = "\n\n".join(context_chunks[:3])
        
        # Create prompt optimized for Granite 3.3
        prompt = f"""Based on the following context from academic materials, please answer the question accurately and concisely.

Context:
{context}

Question: {question}

Answer:"""
        
        # Format as chat message
        chat = [
            {"role": "user", "content": prompt}
        ]
        
        # Apply chat template
        formatted_prompt = self.tokenizer.apply_chat_template(
            chat,
            tokenize=False,
            add_generation_prompt=True
        )
        
        # Tokenize with proper truncation
        inputs = self.tokenizer(
            formatted_prompt,
            return_tensors="pt",
            truncation=True,
            max_length=2048
        )
        
        # Move inputs to device
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        # Generate response
        try:
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=300,
                    temperature=0.7,
                    top_p=0.9,
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id,
                    eos_token_id=self.tokenizer.eos_token_id
                )
            
            # Decode response
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Extract answer (remove prompt)
            if "Answer:" in response:
                answer = response.split("Answer:")[-1].strip()
            else:
                # Fallback: take everything after the last user message
                answer = response.split(prompt)[-1].strip()
            
            # Clean up answer if needed
            if not answer:
                answer = "I couldn't generate a proper answer. Please try rephrasing your question."
            
            return answer
            
        except Exception as e:
            print(f"Error during generation: {str(e)}")
            return f"Error generating answer: {str(e)}"
