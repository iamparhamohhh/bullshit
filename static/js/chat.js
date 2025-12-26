let isLoading = false;

// Load examples and chat history on page load
document.addEventListener('DOMContentLoaded', async () => {
    await loadExamples();
    await loadChatHistory();
    
    // Focus input
    document.getElementById('questionInput').focus();
    
    // Allow Enter key to send
    document.getElementById('questionInput').addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey && !isLoading) {
            e.preventDefault();
            sendQuestion();
        }
    });
});

async function loadExamples() {
    try {
        const response = await fetch('/api/examples');
        const examples = await response.json();
        
        const examplesList = document.getElementById('examplesList');
        examples.forEach(example => {
            const item = document.createElement('div');
            item.className = 'example-item';
            item.textContent = example;
            item.onclick = () => {
                document.getElementById('questionInput').value = example;
                sendQuestion();
            };
            examplesList.appendChild(item);
        });
    } catch (error) {
        console.error('Error loading examples:', error);
    }
}

async function loadChatHistory() {
    try {
        const response = await fetch('/api/chat/history');
        const history = await response.json();
        
        const chatHistory = document.getElementById('chatHistory');
        const welcomeMsg = chatHistory.querySelector('.welcome-message');
        
        if (history.length > 0) {
            welcomeMsg.style.display = 'none';
            history.forEach(entry => {
                addMessageToChat(entry.question, entry.results, entry.timestamp);
            });
        }
        
        scrollToBottom();
    } catch (error) {
        console.error('Error loading chat history:', error);
    }
}

async function sendQuestion() {
    const input = document.getElementById('questionInput');
    const question = input.value.trim();
    
    if (!question || isLoading) return;
    
    // Hide welcome message if visible
    const welcomeMsg = document.querySelector('.welcome-message');
    if (welcomeMsg) {
        welcomeMsg.style.display = 'none';
    }
    
    // Add question to chat
    addQuestionToChat(question);
    
    // Clear input and disable
    input.value = '';
    isLoading = true;
    input.disabled = true;
    
    // Show loading
    const loadingId = addLoadingMessage();
    
    try {
        const response = await fetch('/api/query', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ question })
        });
        
        const data = await response.json();
        
        // Remove loading
        removeLoadingMessage(loadingId);
        
        if (response.ok && data.success) {
            // Add results to chat
            addResultsToChat(data.results);
        } else {
            addErrorMessage(data.error || 'Failed to process query');
        }
    } catch (error) {
        removeLoadingMessage(loadingId);
        addErrorMessage('Error: ' + error.message);
    } finally {
        isLoading = false;
        input.disabled = false;
        input.focus();
    }
}

function addQuestionToChat(question) {
    const chatHistory = document.getElementById('chatHistory');
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message';
    messageDiv.innerHTML = `
        <div class="message-question">
            ${escapeHtml(question)}
        </div>
        <div class="message-timestamp">${new Date().toLocaleTimeString()}</div>
    `;
    chatHistory.appendChild(messageDiv);
    scrollToBottom();
}

function addResultsToChat(results) {
    const chatHistory = document.getElementById('chatHistory');
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message';
    
    let html = '<div class="message-answer">';
    
    results.forEach((result, index) => {
        if (result.error) {
            html += `
                <div class="error-message">
                    <strong>Error:</strong> ${escapeHtml(result.error)}
                </div>
            `;
        } else {
            html += `
                <div class="sql-results">
                    <div class="sql-query">
                        <code>${escapeHtml(result.sql)}</code>
                    </div>
            `;
            
            if (result.params && result.params.length > 0) {
                html += `<div style="margin-top: 8px; color: var(--text-secondary); font-size: 0.9rem;">
                    Parameters: ${result.params.map(p => escapeHtml(String(p))).join(', ')}
                </div>`;
            }
            
            if (result.rows && result.rows.length > 0) {
                html += '<div class="results-table-wrapper" style="overflow-x: auto; margin-top: 15px;">';
                html += '<table class="results-table">';
                html += '<thead><tr>';
                result.columns.forEach(col => {
                    html += `<th>${escapeHtml(col)}</th>`;
                });
                html += '</tr></thead><tbody>';
                result.rows.forEach(row => {
                    html += '<tr>';
                    result.columns.forEach(col => {
                        html += `<td>${escapeHtml(String(row[col] || ''))}</td>`;
                    });
                    html += '</tr>';
                });
                html += '</tbody></table>';
                html += '</div>';
            } else {
                html += '<div style="margin-top: 15px; color: var(--text-secondary);">No results found.</div>';
            }
            
            if (result.explanation) {
                // Convert line breaks to <br> and preserve formatting
                const formattedExplanation = escapeHtml(result.explanation)
                    .replace(/\n\n/g, '</p><p style="margin-top: 10px;">')
                    .replace(/\n/g, '<br>');
                html += `<div class="explanation"><p>${formattedExplanation}</p></div>`;
            }
            
            html += '</div>';
        }
        
        if (index < results.length - 1) {
            html += '<hr style="margin: 20px 0; border: none; border-top: 1px solid var(--border-color);">';
        }
    });
    
    html += '</div>';
    html += `<div class="message-timestamp">${new Date().toLocaleTimeString()}</div>`;
    
    messageDiv.innerHTML = html;
    chatHistory.appendChild(messageDiv);
    scrollToBottom();
}

function addErrorMessage(error) {
    const chatHistory = document.getElementById('chatHistory');
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message';
    messageDiv.innerHTML = `
        <div class="message-answer">
            <div class="error-message">
                <strong>Error:</strong> ${escapeHtml(error)}
            </div>
        </div>
        <div class="message-timestamp">${new Date().toLocaleTimeString()}</div>
    `;
    chatHistory.appendChild(messageDiv);
    scrollToBottom();
}

function addLoadingMessage() {
    const chatHistory = document.getElementById('chatHistory');
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message';
    messageDiv.id = 'loading-message';
    messageDiv.innerHTML = `
        <div class="message-answer">
            <div style="display: flex; align-items: center; gap: 10px; color: var(--text-secondary);">
                <div class="loading"></div>
                <span>Processing your question...</span>
            </div>
        </div>
    `;
    chatHistory.appendChild(messageDiv);
    scrollToBottom();
    return 'loading-message';
}

function removeLoadingMessage(id) {
    const loadingMsg = document.getElementById(id);
    if (loadingMsg) {
        loadingMsg.remove();
    }
}

function scrollToBottom() {
    const chatHistory = document.getElementById('chatHistory');
    chatHistory.scrollTop = chatHistory.scrollHeight;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

async function clearChat() {
    if (!confirm('Are you sure you want to clear the chat history?')) {
        return;
    }
    
    try {
        const response = await fetch('/api/chat/clear', {
            method: 'POST'
        });
        
        if (response.ok) {
            const chatHistory = document.getElementById('chatHistory');
            chatHistory.innerHTML = `
                <div class="welcome-message">
                    <h2>Welcome, ${USER_NAME}!</h2>
                    <p>Chat history cleared. Ask a new question!</p>
                </div>
            `;
            await loadExamples();
        }
    } catch (error) {
        console.error('Error clearing chat:', error);
        alert('Error clearing chat history');
    }
}

async function logout() {
    try {
        const response = await fetch('/logout');
        const data = await response.json();
        if (data.success) {
            window.location.href = '/';
        }
    } catch (error) {
        console.error('Error logging out:', error);
        window.location.href = '/';
    }
}

