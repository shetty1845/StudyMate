from flask import Flask, render_template, request, jsonify, session
import os
from werkzeug.utils import secure_filename
import uuid
import json

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-change-in-production'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

sessions_data = {}

# Load translations
with open('translations.json', 'r', encoding='utf-8') as f:
    translations_data = json.load(f)

# Global variables for lazy loading
_pdf_processor = None
_embedding_manager = None
_qa_engine = None
_text_summarizer = None
_content_translator = None
_chatbot_assistant = None
_quiz_generator = None

def get_pdf_processor():
    global _pdf_processor
    if _pdf_processor is None:
        print("Initializing PDF Processor...")
        from utils.pdf_processor import PDFProcessor
        _pdf_processor = PDFProcessor()
    return _pdf_processor

def get_embedding_manager():
    global _embedding_manager
    if _embedding_manager is None:
        print("Initializing Embedding Manager...")
        from utils.embeddings import EmbeddingManager
        _embedding_manager = EmbeddingManager()
    return _embedding_manager

def get_qa_engine():
    global _qa_engine
    if _qa_engine is None:
        print("Initializing QA Engine (this may take a moment)...")
        from utils.qa_engine import QAEngine
        _qa_engine = QAEngine()
    return _qa_engine

def get_text_summarizer():
    global _text_summarizer
    if _text_summarizer is None:
        print("Initializing Text Summarizer (this may take a moment)...")
        from utils.text_summarizer import TextSummarizer
        _text_summarizer = TextSummarizer()
    return _text_summarizer

def get_content_translator():
    global _content_translator
    if _content_translator is None:
        print("Initializing Content Translator...")
        from utils.content_translator import ContentTranslator
        _content_translator = ContentTranslator()
    return _content_translator

def get_chatbot_assistant():
    global _chatbot_assistant
    if _chatbot_assistant is None:
        print("Initializing Chatbot Assistant...")
        from utils.chatbot_assistant import ChatbotAssistant
        _chatbot_assistant = ChatbotAssistant()
    return _chatbot_assistant

def get_quiz_generator():
    global _quiz_generator
    if _quiz_generator is None:
        print("Initializing Quiz Generator...")
        from utils.quiz_generator import QuizGenerator
        _quiz_generator = QuizGenerator()
    return _quiz_generator

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/translations')
def get_translations():
    return jsonify(translations_data)

@app.route('/chat', methods=['POST'])
def chat():
    """Handle chatbot conversations"""
    try:
        data = request.get_json()
        user_message = data.get('message', '').strip()
        session_id = session.get('session_id')
        
        if not user_message:
            return jsonify({'error': 'Please provide a message'}), 400
        
        # Get context if available
        context = None
        if session_id and session_id in sessions_data:
            context = f"User has uploaded {len(sessions_data[session_id]['files'])} PDF(s)"
        
        chatbot = get_chatbot_assistant()
        response = chatbot.generate_response(user_message, context=context)
        
        return jsonify({
            'success': True,
            'response': response
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/suggested-questions', methods=['POST'])
def get_suggested_questions():
    """Generate suggested questions from uploaded content"""
    try:
        session_id = session.get('session_id')
        
        if not session_id or session_id not in sessions_data:
            return jsonify({'error': 'Please upload PDFs first'}), 400
        
        chunks = sessions_data[session_id]['chunks'][:5]  # First 5 chunks
        combined_text = " ".join(chunks)[:1500]  # Limit text
        
        chatbot = get_chatbot_assistant()
        questions = chatbot.generate_suggested_questions(combined_text)
        
        return jsonify({
            'success': True,
            'questions': questions
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/upload', methods=['POST'])
def upload_files():
    try:
        if 'files[]' not in request.files:
            return jsonify({'error': 'No files uploaded'}), 400
        
        files = request.files.getlist('files[]')
        
        if not files or files[0].filename == '':
            return jsonify({'error': 'No files selected'}), 400
        
        session_id = str(uuid.uuid4())
        session['session_id'] = session_id
        
        uploaded_files = []
        all_chunks = []
        
        pdf_processor = get_pdf_processor()
        
        for file in files:
            if file and file.filename.endswith('.pdf'):
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], f"{session_id}_{filename}")
                file.save(filepath)
                
                chunks = pdf_processor.process_pdf(filepath)
                all_chunks.extend(chunks)
                
                uploaded_files.append({
                    'name': filename,
                    'pages': len(chunks)
                })
        
        if not all_chunks:
            return jsonify({'error': 'No text could be extracted from PDFs'}), 400
        
        embedding_manager = get_embedding_manager()
        embedding_manager.create_index(all_chunks)
        
        sessions_data[session_id] = {
            'chunks': all_chunks,
            'files': uploaded_files
        }
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'files': uploaded_files,
            'total_chunks': len(all_chunks)
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/ask', methods=['POST'])
def ask_question():
    try:
        data = request.get_json()
        question = data.get('question', '').strip()
        target_lang = data.get('target_lang', 'en')
        session_id = session.get('session_id')
        
        if not question:
            return jsonify({'error': 'Please provide a question'}), 400
        
        if not session_id or session_id not in sessions_data:
            return jsonify({'error': 'Please upload PDFs first'}), 400
        
        embedding_manager = get_embedding_manager()
        qa_engine = get_qa_engine()
        
        relevant_chunks = embedding_manager.search(question, k=5)
        answer = qa_engine.generate_answer(question, relevant_chunks)
        
        # Translate answer if needed
        if target_lang != 'en':
            translator = get_content_translator()
            answer = translator.translate_text(answer, target_lang=target_lang, source_lang='en')
        
        return jsonify({
            'success': True,
            'question': question,
            'answer': answer,
            'sources': [chunk[:200] + '...' for chunk in relevant_chunks[:3]],
            'translated': target_lang != 'en'
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/summarize', methods=['POST'])
def summarize_document():
    try:
        data = request.get_json()
        summary_type = data.get('summary_type', 'concise')
        target_lang = data.get('target_lang', 'en')
        session_id = session.get('session_id')
        
        if not session_id or session_id not in sessions_data:
            return jsonify({'error': 'Please upload PDFs first'}), 400
        
        chunks = sessions_data[session_id]['chunks']
        
        text_summarizer = get_text_summarizer()
        summary = text_summarizer.summarize_chunks(chunks, max_chunks=15)
        
        # Translate summary if needed
        if target_lang != 'en':
            translator = get_content_translator()
            summary = translator.translate_text(summary, target_lang=target_lang, source_lang='en')
        
        return jsonify({
            'success': True,
            'summary': summary,
            'summary_type': summary_type,
            'translated': target_lang != 'en'
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/generate-quiz', methods=['POST'])
def generate_quiz():
    """Generate quiz from uploaded content"""
    try:
        data = request.get_json()
        num_questions = data.get('num_questions', 5)
        session_id = session.get('session_id')
        
        if not session_id or session_id not in sessions_data:
            return jsonify({'error': 'Please upload PDFs first'}), 400
        
        chunks = sessions_data[session_id]['chunks']
        
        quiz_gen = get_quiz_generator()
        quiz = quiz_gen.generate_quiz(chunks, num_questions=num_questions)
        
        return jsonify({
            'success': True,
            'quiz': quiz
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/clear', methods=['POST'])
def clear_session():
    try:
        session_id = session.get('session_id')
        
        if session_id and session_id in sessions_data:
            for file_info in sessions_data[session_id]['files']:
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], f"{session_id}_{file_info['name']}")
                if os.path.exists(filepath):
                    os.remove(filepath)
            
            del sessions_data[session_id]
        
        session.clear()
        return jsonify({'success': True})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("=" * 60)
    print("🚀 StudyMate Server Starting...")
    print("=" * 60)
    print("📌 Models will load on first use (lazy loading)")
    print("📌 Chatbot, Quiz Generator & Translator available!")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5000)
