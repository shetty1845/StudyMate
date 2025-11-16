from transformers import AutoTokenizer, AutoModelForCausalLM
import torch

class TextSummarizer:
    def __init__(self):
        """Initialize the text summarizer with IBM Granite model"""
        print("Loading IBM Granite model for text summarization...")
        
        model_name = "ibm-granite/granite-3.3-2b-instruct"
        
        # Load tokenizer and model
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        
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
        
        print(f"Summarizer loaded successfully on {self.device}")
    
    def summarize_text(self, text, summary_type="concise"):
        """
        Generate summary of the provided text
        
        Args:
            text: Text to summarize
            summary_type: Type of summary - "concise", "detailed", or "bullet_points"
            
        Returns:
            Generated summary
        """
        # Truncate text if too long (keep first 3000 characters)
        if len(text) > 3000:
            text = text[:3000] + "..."
        
        # Create prompt based on summary type
        if summary_type == "concise":
            prompt = f"""Please provide a concise summary of the following text in 3-5 sentences:

Text:
{text}

Summary:"""
        elif summary_type == "detailed":
            prompt = f"""Please provide a detailed summary of the following text, covering all major points:

Text:
{text}

Summary:"""
        else:  # bullet_points
            prompt = f"""Please summarize the following text in bullet points, highlighting the key information:

Text:
{text}

Summary:"""
        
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
        
        # Generate summary
        try:
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=400,
                    temperature=0.7,
                    top_p=0.9,
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id,
                    eos_token_id=self.tokenizer.eos_token_id
                )
            
            # Decode response
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Extract summary (remove prompt)
            if "Summary:" in response:
                summary = response.split("Summary:")[-1].strip()
            else:
                # Fallback: take everything after the prompt
                summary = response.split(prompt)[-1].strip()
            
            # Clean up answer if needed
            if not summary:
                summary = "Unable to generate summary. Please try again."
            
            return summary
            
        except Exception as e:
            print(f"Error during summarization: {str(e)}")
            return f"Error generating summary: {str(e)}"
    
    def summarize_chunks(self, text_chunks, max_chunks=10):
        """
        Summarize multiple text chunks and combine them
        
        Args:
            text_chunks: List of text chunks
            max_chunks: Maximum number of chunks to summarize
            
        Returns:
            Combined summary
        """
        # Take only the first max_chunks
        chunks_to_summarize = text_chunks[:max_chunks]
        
        # Combine chunks with newlines
        combined_text = "\n\n".join(chunks_to_summarize)
        
        # Generate detailed summary of combined chunks
        return self.summarize_text(combined_text, summary_type="detailed")
    
    def batch_summarize(self, text_list):
        """
        Summarize multiple texts separately
        
        Args:
            text_list: List of texts to summarize
            
        Returns:
            List of summaries
        """
        summaries = []
        for text in text_list:
            summary = self.summarize_text(text, summary_type="concise")
            summaries.append(summary)
        return summaries
