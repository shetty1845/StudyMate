// Global variables
let selectedFiles = [];
let sessionId = null;
let selectedSummaryType = 'concise';
let selectedQuizCount = 5;
let currentLanguage = 'en';
let translations = {};
let currentQuiz = null;
let userAnswers = {};
let chatbotOpen = false;

// Load translations on page load
async function loadTranslations() {
    try {
        const response = await fetch('/translations');
        translations = await response.json();
        
        const savedLang = localStorage.getItem('selectedLanguage') || 'en';
        currentLanguage = savedLang;
        
        const languageSelect = document.getElementById('languageSelect');
        if (languageSelect) {
            languageSelect.value = savedLang;
        }
        
        applyTranslations(savedLang);
    } catch (error) {
        console.error('Error loading translations:', error);
    }
}

// Apply translations to the page
function applyTranslations(lang) {
    if (!translations[lang]) return;
    
    const t = translations[lang].translations;
    document.documentElement.setAttribute('lang', lang);
    
    document.querySelectorAll('[data-i18n]').forEach(element => {
        const key = element.getAttribute('data-i18n');
        if (t[key]) {
            const emoji = element.textContent.match(/^[\u{1F300}-\u{1F9FF}]|^[\u{2600}-\u{26FF}]/u);
            const prefix = emoji ? emoji[0] + ' ' : '';
            
            if (element.tagName === 'BUTTON' || element.tagName === 'H1' || 
                element.tagName === 'H2' || element.tagName === 'H3' || 
                element.tagName === 'P' || element.tagName === 'LABEL' ||
                element.tagName === 'OPTION' || element.tagName === 'SPAN') {
                element.textContent = prefix + t[key];
            }
        }
    });
    
    document.querySelectorAll('[data-i18n-placeholder]').forEach(element => {
        const key = element.getAttribute('data-i18n-placeholder');
        if (t[key]) {
            element.placeholder = t[key];
        }
    });
    
    currentLanguage = lang;
}

function getTranslation(key) {
    if (translations[currentLanguage] && translations[currentLanguage].translations[key]) {
        return translations[currentLanguage].translations[key];
    }
    return key;
}

// DOM elements
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const fileList = document.getElementById('fileList');
const uploadBtn = document.getElementById('uploadBtn');
const uploadSection = document.getElementById('uploadSection');
const statusSection = document.getElementById('statusSection');
const qaSection = document.getElementById('qaSection');
const statusText = document.getElementById('statusText');
const questionInput = document.getElementById('questionInput');
const askBtn = document.getElementById('askBtn');
const conversationArea = document.getElementById('conversationArea');
const clearBtn = document.getElementById('clearBtn');
const documentsInfo = document.getElementById('documentsInfo');

// Initialize on page load
document.addEventListener('DOMContentLoaded', async function() {
    await loadTranslations();
    
    // Language selector
    const languageSelect = document.getElementById('languageSelect');
    if (languageSelect) {
        languageSelect.addEventListener('change', function() {
            const selectedLang = this.value;
            applyTranslations(selectedLang);
            localStorage.setItem('selectedLanguage', selectedLang);
            
            document.body.style.opacity = '0.8';
            setTimeout(() => {
                document.body.style.opacity = '1';
            }, 200);
            
            showNotification(`Language changed to ${translations[selectedLang].name}`);
        });
    }
    
    // Summary type buttons
    const summaryTypeButtons = document.querySelectorAll('.summary-type-buttons .btn-option');
    summaryTypeButtons.forEach(button => {
        button.addEventListener('click', function() {
            summaryTypeButtons.forEach(btn => btn.classList.remove('active'));
            this.classList.add('active');
            selectedSummaryType = this.getAttribute('data-type');
        });
    });
    
    // Quiz count buttons
    const quizCountButtons = document.querySelectorAll('.quiz-count-buttons .btn-option');
    quizCountButtons.forEach(button => {
        button.addEventListener('click', function() {
            quizCountButtons.forEach(btn => btn.classList.remove('active'));
            this.classList.add('active');
            selectedQuizCount = parseInt(this.getAttribute('data-count'));
        });
    });
    
    // Summarize button
    const summarizeBtn = document.getElementById('summarizeBtn');
    if (summarizeBtn) {
        summarizeBtn.addEventListener('click', generateSummary);
    }
    
    // Chatbot input enter key
    const chatbotInput = document.getElementById('chatbotInput');
    if (chatbotInput) {
        chatbotInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendChatMessage();
            }
        });
        
        // Auto-resize textarea
        chatbotInput.addEventListener('input', function() {
            this.style.height = 'auto';
            this.style.height = (this.scrollHeight) + 'px';
        });
    }
    
    document.documentElement.style.scrollBehavior = 'smooth';
    
    // Show chatbot after 2 seconds
    setTimeout(() => {
        const badge = document.getElementById('chatbotBadge');
        if (badge && !chatbotOpen) {
            badge.style.display = 'flex';
        }
    }, 2000);
});

// Event listeners
if (uploadArea) {
    uploadArea.addEventListener('click', () => fileInput.click());
}

if (fileInput) {
    fileInput.addEventListener('change', handleFileSelect);
}

if (uploadBtn) {
    uploadBtn.addEventListener('click', uploadFiles);
}

if (askBtn) {
    askBtn.addEventListener('click', askQuestion);
}

if (clearBtn) {
    clearBtn.addEventListener('click', clearSession);
}

// Drag and drop
if (uploadArea) {
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('drag-over');
    });

    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('drag-over');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('drag-over');
        const files = Array.from(e.dataTransfer.files).filter(f => f.type === 'application/pdf');
        handleFiles(files);
    });
}

// Chatbot functions
function toggleChatbot() {
    const widget = document.getElementById('chatbotWidget');
    const badge = document.getElementById('chatbotBadge');
    chatbotOpen = !chatbotOpen;
    
    if (chatbotOpen) {
        widget.classList.add('open');
        if (badge) badge.style.display = 'none';
    } else {
        widget.classList.remove('open');
    }
}

async function sendChatMessage() {
    const chatbotInput = document.getElementById('chatbotInput');
    const message = chatbotInput.value.trim();
    
    if (!message) return;
    
    // Add user message to chat
    addChatMessage(message, 'user');
    chatbotInput.value = '';
    chatbotInput.style.height = 'auto';
    
    // Show typing indicator
    showTypingIndicator();
    
    try {
        const response = await fetch('/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ message })
        });
        
        const data = await response.json();
        
        removeTypingIndicator();
        
        if (data.success) {
            addChatMessage(data.response, 'bot');
        } else {
            addChatMessage('Sorry, I encountered an error. Please try again.', 'bot');
        }
    } catch (error) {
        removeTypingIndicator();
        addChatMessage('Sorry, I encountered an error. Please try again.', 'bot');
    }
}

function sendSuggestedQuestion(question) {
    const chatbotInput = document.getElementById('chatbotInput');
    chatbotInput.value = question;
    sendChatMessage();
}

function addChatMessage(message, sender) {
    const messagesContainer = document.getElementById('chatbotMessages');
    const messageDiv = document.createElement('div');
    messageDiv.className = sender === 'user' ? 'user-message' : 'bot-message';
    
    if (sender === 'bot') {
        messageDiv.innerHTML = `
            <div class="message-avatar">🤖</div>
            <div class="message-content">
                <p>${escapeHtml(message)}</p>
            </div>
        `;
    } else {
        messageDiv.innerHTML = `
            <div class="message-content">
                <p>${escapeHtml(message)}</p>
            </div>
            <div class="message-avatar">👤</div>
        `;
    }
    
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function showTypingIndicator() {
    const messagesContainer = document.getElementById('chatbotMessages');
    const typingDiv = document.createElement('div');
    typingDiv.className = 'bot-message typing-indicator';
    typingDiv.id = 'typingIndicator';
    typingDiv.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-content">
            <div class="typing-dots">
                <span></span><span></span><span></span>
            </div>
        </div>
    `;
    messagesContainer.appendChild(typingDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function removeTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) {
        indicator.remove();
    }
}

// File handling
function handleFileSelect(e) {
    const files = Array.from(e.target.files);
    handleFiles(files);
}

function handleFiles(files) {
    selectedFiles = [...selectedFiles, ...files];
    displayFileList();
    if (uploadBtn) {
        uploadBtn.style.display = selectedFiles.length > 0 ? 'block' : 'none';
    }
}

function displayFileList() {
    if (!fileList) return;
    
    fileList.innerHTML = '';
    selectedFiles.forEach((file, index) => {
        const fileItem = document.createElement('div');
        fileItem.className = 'file-item';
        fileItem.innerHTML = `
            <div class="file-info">
                <span class="file-icon">📄</span>
                <span>${escapeHtml(file.name)}</span>
            </div>
            <button class="remove-file" onclick="removeFile(${index})">✕</button>
        `;
        fileList.appendChild(fileItem);
    });
}

function removeFile(index) {
    selectedFiles.splice(index, 1);
    displayFileList();
    if (uploadBtn) {
        uploadBtn.style.display = selectedFiles.length > 0 ? 'block' : 'none';
    }
}

// Upload files
async function uploadFiles() {
    if (selectedFiles.length === 0) return;
    
    const formData = new FormData();
    selectedFiles.forEach(file => {
        formData.append('files[]', file);
    });
    
    uploadSection.style.display = 'none';
    statusSection.style.display = 'block';
    statusText.textContent = getTranslation('processing');
    
    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (data.success) {
            sessionId = data.session_id;
            statusText.textContent = getTranslation('processing_complete');
            
            setTimeout(() => {
                statusSection.style.display = 'none';
                const featureSection = document.getElementById('featureSection');
                if (featureSection) {
                    featureSection.style.display = 'block';
                }
                
                const fileNames = data.files.map(f => f.name).join(', ');
                if (documentsInfo) {
                    documentsInfo.textContent = `${getTranslation('loaded_documents')} ${data.files.length} ${getTranslation('documents')} ${fileNames}`;
                }
                
                // Load suggested questions
                loadSuggestedQuestions();
            }, 1500);
        } else {
            throw new Error(data.error || 'Upload failed');
        }
    } catch (error) {
        statusText.textContent = `${getTranslation('error')}: ${error.message}`;
        setTimeout(() => {
            statusSection.style.display = 'none';
            uploadSection.style.display = 'block';
        }, 3000);
    }
}

// Load suggested questions
async function loadSuggestedQuestions() {
    try {
        const response = await fetch('/suggested-questions', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        
        if (data.success && data.questions) {
            const container = document.getElementById('suggestedContentQuestions');
            const suggestionsDiv = document.getElementById('contentSuggestions');
            
            if (container && suggestionsDiv) {
                container.innerHTML = '';
                data.questions.forEach(question => {
                    const chip = document.createElement('button');
                    chip.className = 'suggestion-chip';
                    chip.textContent = question;
                    chip.onclick = () => {
                        document.getElementById('questionInput').value = question;
                        askQuestion();
                    };
                    container.appendChild(chip);
                });
                suggestionsDiv.style.display = 'block';
            }
        }
    } catch (error) {
        console.error('Error loading suggested questions:', error);
    }
}

// Show sections
function showFeatureSection() {
    if (qaSection) qaSection.style.display = 'none';
    
    const summarySection = document.getElementById('summarySection');
    if (summarySection) summarySection.style.display = 'none';
    
    const quizSection = document.getElementById('quizSection');
    if (quizSection) quizSection.style.display = 'none';
    
    const featureSection = document.getElementById('featureSection');
    if (featureSection) featureSection.style.display = 'block';
}

function showQASection() {
    const featureSection = document.getElementById('featureSection');
    if (featureSection) featureSection.style.display = 'none';
    
    if (qaSection) qaSection.style.display = 'block';
}

function showSummarySection() {
    const featureSection = document.getElementById('featureSection');
    if (featureSection) featureSection.style.display = 'none';
    
    const summarySection = document.getElementById('summarySection');
    if (summarySection) summarySection.style.display = 'block';
}

function showQuizSection() {
    const featureSection = document.getElementById('featureSection');
    if (featureSection) featureSection.style.display = 'none';
    
    const quizSection = document.getElementById('quizSection');
    if (quizSection) quizSection.style.display = 'block';
}

// Ask question
async function askQuestion() {
    if (!questionInput) return;
    
    const question = questionInput.value.trim();
    
    if (!question) {
        alert(getTranslation('enter_question'));
        return;
    }
    
    askBtn.disabled = true;
    askBtn.textContent = getTranslation('generating_answer');
    
    if (currentLanguage !== 'en') {
        askBtn.textContent += ' & Translating...';
    }
    
    try {
        const response = await fetch('/ask', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ 
                question: question,
                target_lang: currentLanguage
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            displayQAPair(data.question, data.answer, data.sources, data.translated);
            questionInput.value = '';
            
            if (data.translated) {
                showNotification(`Answer translated to ${translations[currentLanguage].name}`);
            }
        } else {
            throw new Error(data.error || 'Failed to get answer');
        }
    } catch (error) {
        alert(`${getTranslation('error')}: ${error.message}`);
    } finally {
        askBtn.disabled = false;
        askBtn.textContent = getTranslation('ask_question_btn');
    }
}

// Display Q&A pair
function displayQAPair(question, answer, sources, translated = false) {
    if (!conversationArea) return;
    
    const qaPair = document.createElement('div');
    qaPair.className = 'qa-pair';
    
    let sourcesHTML = '';
    if (sources && sources.length > 0) {
        sourcesHTML = `
            <div class="sources">
                <span class="sources-label">📚 ${getTranslation('sources_label')}</span>
                ${sources.map((src, idx) => `<p><strong>${getTranslation('source')} ${idx + 1}:</strong> ${escapeHtml(src)}</p>`).join('')}
            </div>
        `;
    }
    
    let translationBadge = '';
    if (translated && currentLanguage !== 'en') {
        translationBadge = `
            <span class="translation-badge">
                🌐 Translated to ${translations[currentLanguage].name}
            </span>
        `;
    }
    
    qaPair.innerHTML = `
        <div class="question-block">
            <span class="question-label">❓ ${getTranslation('question_label')}</span>
            <p>${escapeHtml(question)}</p>
        </div>
        <div class="answer-block">
            <span class="answer-label">💡 ${getTranslation('answer_label')}</span>
            ${translationBadge}
            <p>${escapeHtml(answer)}</p>
            ${sourcesHTML}
        </div>
    `;
    
    conversationArea.appendChild(qaPair);
    conversationArea.scrollTop = conversationArea.scrollHeight;
}

// Generate summary
async function generateSummary() {
    const summarizeBtn = document.getElementById('summarizeBtn');
    const summaryResult = document.getElementById('summaryResult');
    const summaryText = document.getElementById('summaryText');
    
    if (!summarizeBtn || !summaryResult || !summaryText) return;
    
    summarizeBtn.disabled = true;
    summarizeBtn.textContent = getTranslation('generating_summary');
    
    if (currentLanguage !== 'en') {
        summarizeBtn.textContent += ' & Translating...';
    }
    
    summaryResult.style.display = 'none';
    
    try {
        const response = await fetch('/summarize', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ 
                summary_type: selectedSummaryType,
                target_lang: currentLanguage
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            summaryText.innerHTML = '';
            
            const summaryParagraph = document.createElement('p');
            summaryParagraph.textContent = data.summary;
            summaryText.appendChild(summaryParagraph);
            
            if (data.translated && currentLanguage !== 'en') {
                const translationNote = document.createElement('div');
                translationNote.className = 'translation-indicator';
                translationNote.innerHTML = `
                    <span class="translation-badge">
                        🌐 Translated to ${translations[currentLanguage].name}
                    </span>
                `;
                summaryText.appendChild(translationNote);
                
                showNotification(`Summary translated to ${translations[currentLanguage].name}`);
            }
            
            summaryResult.style.display = 'block';
            summaryResult.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        } else {
            throw new Error(data.error || 'Failed to generate summary');
        }
    } catch (error) {
        alert(`${getTranslation('error')}: ${error.message}`);
    } finally {
        summarizeBtn.disabled = false;
        summarizeBtn.textContent = getTranslation('generate_summary');
    }
}

// Generate quiz
async function generateQuiz() {
    const generateQuizBtn = document.getElementById('generateQuizBtn');
    const quizContainer = document.getElementById('quizContainer');
    const quizContent = document.getElementById('quizContent');
    const quizResults = document.getElementById('quizResults');
    
    if (!generateQuizBtn || !quizContainer || !quizContent) return;
    
    generateQuizBtn.disabled = true;
    generateQuizBtn.textContent = 'Generating Quiz...';
    
    if (quizResults) quizResults.style.display = 'none';
    userAnswers = {};
    
    try {
        const response = await fetch('/generate-quiz', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ 
                num_questions: selectedQuizCount
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            currentQuiz = data.quiz;
            displayQuiz(data.quiz);
            quizContainer.style.display = 'block';
            quizContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
            showNotification('Quiz generated successfully!');
        } else {
            throw new Error(data.error || 'Failed to generate quiz');
        }
    } catch (error) {
        alert(`Error: ${error.message}`);
    } finally {
        generateQuizBtn.disabled = false;
        generateQuizBtn.textContent = 'Generate Quiz';
    }
}

// Display quiz
function displayQuiz(quiz) {
    const quizContent = document.getElementById('quizContent');
    if (!quizContent) return;
    
    quizContent.innerHTML = '';
    
    quiz.forEach((question, index) => {
        const questionDiv = document.createElement('div');
        questionDiv.className = 'quiz-question';
        
        const optionsHTML = question.options.map((option, optIndex) => `
            <label class="quiz-option">
                <input type="radio" name="question_${index}" value="${optIndex}" 
                       onchange="selectAnswer(${index}, ${optIndex})">
                <span>${escapeHtml(option)}</span>
            </label>
        `).join('');
        
        questionDiv.innerHTML = `
            <h4>Question ${index + 1}</h4>
            <p class="quiz-question-text">${escapeHtml(question.question)}</p>
            <div class="quiz-options">
                ${optionsHTML}
            </div>
        `;
        
        quizContent.appendChild(questionDiv);
    });
}

// Select answer
function selectAnswer(questionIndex, answerIndex) {
    userAnswers[questionIndex] = answerIndex;
}

// Submit quiz
function submitQuiz() {
    if (!currentQuiz) return;
    
    if (Object.keys(userAnswers).length < currentQuiz.length) {
        alert('Please answer all questions before submitting!');
        return;
    }
    
    let score = 0;
    const results = [];
    
    currentQuiz.forEach((question, index) => {
        const userAnswer = userAnswers[index];
        const correct = userAnswer === question.correct_answer;
        
        if (correct) score++;
        
        results.push({
            question: question.question,
            userAnswer: question.options[userAnswer],
            correctAnswer: question.options[question.correct_answer],
            correct: correct
        });
    });
    
    displayQuizResults(score, results);
}

// Display quiz results
function displayQuizResults(score, results) {
    const quizResults = document.getElementById('quizResults');
    const quizContainer = document.getElementById('quizContainer');
    
    if (!quizResults) return;
    
    const percentage = (score / results.length * 100).toFixed(1);
    
    let resultHTML = `
        <div class="quiz-score">
            <h3>Quiz Results</h3>
            <div class="score-display">
                <div class="score-circle">
                    <span class="score-number">${score}/${results.length}</span>
                    <span class="score-percentage">${percentage}%</span>
                </div>
            </div>
        </div>
        <div class="quiz-review">
            <h4>Review Your Answers:</h4>
    `;
    
    results.forEach((result, index) => {
        const icon = result.correct ? '✅' : '❌';
        const statusClass = result.correct ? 'correct' : 'incorrect';
        
        resultHTML += `
            <div class="quiz-result-item ${statusClass}">
                <h5>${icon} Question ${index + 1}</h5>
                <p class="result-question">${escapeHtml(result.question)}</p>
                <p><strong>Your Answer:</strong> ${escapeHtml(result.userAnswer)}</p>
                ${!result.correct ? `<p><strong>Correct Answer:</strong> ${escapeHtml(result.correctAnswer)}</p>` : ''}
            </div>
        `;
    });
    
    resultHTML += '</div>';
    
    quizResults.innerHTML = resultHTML;
    quizResults.style.display = 'block';
    
    if (quizContainer) quizContainer.style.display = 'none';
    
    quizResults.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// Clear session
async function clearSession() {
    if (!confirm(getTranslation('confirm_clear'))) {
        return;
    }
    
    try {
        const response = await fetch('/clear', {
            method: 'POST'
        });
        
        const data = await response.json();
        
        if (data.success) {
            selectedFiles = [];
            sessionId = null;
            currentQuiz = null;
            userAnswers = {};
            
            if (conversationArea) conversationArea.innerHTML = '';
            if (qaSection) qaSection.style.display = 'none';
            
            const summarySection = document.getElementById('summarySection');
            if (summarySection) summarySection.style.display = 'none';
            
            const quizSection = document.getElementById('quizSection');
            if (quizSection) quizSection.style.display = 'none';
            
            const featureSection = document.getElementById('featureSection');
            if (featureSection) featureSection.style.display = 'none';
            
            if (uploadSection) uploadSection.style.display = 'block';
            if (fileList) fileList.innerHTML = '';
            if (uploadBtn) uploadBtn.style.display = 'none';
            
            const summaryResult = document.getElementById('summaryResult');
            if (summaryResult) summaryResult.style.display = 'none';
            
            const quizResults = document.getElementById('quizResults');
            if (quizResults) quizResults.style.display = 'none';
            
            const quizContainer = document.getElementById('quizContainer');
            if (quizContainer) quizContainer.style.display = 'none';
            
            showNotification('Session cleared successfully');
        }
    } catch (error) {
        alert(`${getTranslation('error')}: ${error.message}`);
    }
}

// Enter key handlers
if (questionInput) {
    questionInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            askQuestion();
        }
    });
}

// Utility functions
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function showNotification(message) {
    const existing = document.querySelector('.notification-toast');
    if (existing) {
        existing.remove();
    }
    
    const notification = document.createElement('div');
    notification.className = 'notification-toast';
    notification.textContent = message;
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.classList.add('show');
    }, 10);
    
    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Ripple effect
document.addEventListener('click', function(e) {
    if (e.target.classList.contains('btn') && !e.target.classList.contains('no-ripple')) {
        const ripple = document.createElement('span');
        ripple.classList.add('ripple');
        
        const rect = e.target.getBoundingClientRect();
        const size = Math.max(rect.width, rect.height);
        const x = e.clientX - rect.left - size / 2;
        const y = e.clientY - rect.top - size / 2;
        
        ripple.style.width = ripple.style.height = size + 'px';
        ripple.style.left = x + 'px';
        ripple.style.top = y + 'px';
        
        e.target.appendChild(ripple);
        
        setTimeout(() => ripple.remove(), 600);
    }
});

document.body.style.transition = 'opacity 0.3s ease';
