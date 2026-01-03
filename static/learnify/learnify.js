// CSRF helper (Django)
function getCookie(name) {
  const value = `; ${document.cookie}` ;
  const parts = value.split(`; ${name}=` );
  if (parts.length === 2) return decodeURIComponent(parts.pop().split(';').shift());
  return null;
}
const csrftoken = getCookie('csrftoken');

// Root UI creation
function ensureLearnifyUI() {
  console.log('Learnify: Initializing UI...');
  if (document.getElementById('learnify-fab')) {
    console.log('Learnify: FAB already exists');
    return; // already added
  }

  console.log('Learnify: Creating floating button...');
  const fab = document.createElement('div');
  fab.id = 'learnify-fab';
  fab.title = 'Learnify Assistant';
  fab.innerHTML = '<span>💡</span>';
  fab.style.cssText = `
    position: fixed;
    right: 20px;
    bottom: 20px;
    width: 56px;
    height: 56px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #2563eb;
    color: #fff;
    font-weight: bold;
    box-shadow: 0 8px 24px rgba(0,0,0,.2);
    cursor: pointer;
    z-index: 9998;
    font-size: 22px;
  `;
  document.body.appendChild(fab);

  console.log('Learnify: Creating chat container...');
  const chat = document.createElement('div');
  chat.id = 'learnify-chat';
  chat.innerHTML = `
    <div id="learnify-header">
      <div>Learnify Assistant</div>
      <button id="learnify-close" aria-label="Close" style="background:transparent;border:none;color:#fff;font-weight:700;font-size:18px;cursor:pointer">&times;</button>
    </div>
    <div id="learnify-body"></div>
    <div id="learnify-input">
      <textarea id="learnify-text" placeholder="Ask Learnify..."></textarea>
      <button id="learnify-send">Send</button>
    </div>
  `;
  chat.style.cssText = `
    position: fixed;
    right: 20px;
    bottom: 90px;
    width: 360px;
    max-width: 92vw;
    height: 480px;
    background: #fff;
    border: 1px solid #e5e7eb;
    border-radius: 12px;
    box-shadow: 0 12px 36px rgba(0,0,0,.18);
    display: none;
    flex-direction: column;
    overflow: hidden;
    z-index: 9999;
  `;
  document.body.appendChild(chat);

  // Events
  fab.addEventListener('click', () => {
    console.log('Learnify: FAB clicked, toggling chat');
    const chat = document.getElementById('learnify-chat');
    console.log('Learnify: Chat element:', chat);
    if (chat) {
      const isOpen = chat.classList.contains('open') || chat.style.display === 'flex';
      console.log('Learnify: Chat currently open:', isOpen);

      if (isOpen) {
        chat.classList.remove('open');
        chat.style.display = 'none';
        console.log('Learnify: Chat closed');
      } else {
        chat.classList.add('open');
        chat.style.display = 'flex';
        console.log('Learnify: Chat opened');
      }
    } else {
      console.log('Learnify: Chat element not found!');
    }
  });
  document.getElementById('learnify-close').addEventListener('click', () => {
    console.log('Learnify: Close button clicked');
    const chat = document.getElementById('learnify-chat');
    if (chat) {
      chat.classList.remove('open');
      chat.style.display = 'none';
      console.log('Learnify: Chat closed via close button');
    }
  });
  document.getElementById('learnify-send').addEventListener('click', sendLearnify);
  document.getElementById('learnify-text').addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      sendLearnify();
    }
  });

  console.log('Learnify: UI initialization complete');
}

function appendUserMessage(text) {
  console.log('Learnify: Appending user message:', text);
  const body = document.getElementById('learnify-body');
  const div = document.createElement('div');
  div.className = 'learnify-msg learnify-user';
  div.textContent = text;
  div.style.cssText = `
    margin: 10px 0;
    max-width: 90%;
    margin-left: auto;
    padding: 10px 12px;
    background: #dbeafe;
    border-radius: 10px;
    line-height: 1.4;
    font-size: 14px;
  `;
  body.appendChild(div);
  body.scrollTop = body.scrollHeight;
}

function appendBotHTML(html) {
  console.log('Learnify: Appending bot message:', html);
  const body = document.getElementById('learnify-body');
  const div = document.createElement('div');
  div.className = 'learnify-msg learnify-bot';
  div.innerHTML = html;
  div.style.cssText = `
    margin: 10px 0;
    max-width: 90%;
    margin-right: auto;
    padding: 10px 12px;
    background: #f3f4f6;
    border-radius: 10px;
    line-height: 1.4;
    font-size: 14px;
  `;
  body.appendChild(div);
  body.scrollTop = body.scrollHeight;
}

let learnifyBusy = false;

async function sendLearnify() {
  if (learnifyBusy) return; // avoid double sends
  const input = document.getElementById('learnify-text');
  const msg = (input.value || '').trim();
  if (!msg) return;

  learnifyBusy = true;
  appendUserMessage(msg);
  input.value = '';

  // show a tiny typing indicator
  const typingId = `typing-${Date.now()}` ;
  appendBotHTML(`<span id="${typingId}">Thinking…</span>` );

  try {
    console.log('Learnify: Sending request to server...');
    const res = await fetch('/assessment/learnify/chat/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': csrftoken,
        'X-Requested-With': 'XMLHttpRequest'
      },
      body: JSON.stringify({ message: msg })
    });

    const data = await res.json();
    // remove typing
    const t = document.getElementById(typingId);
    if (t) t.parentNode.remove();

    if (!res.ok) {
      console.log('Learnify: Error response:', data);
      appendBotHTML(`<p>${(data && data.error) ? data.error : 'Error contacting Learnify.'}</p>` );
      learnifyBusy = false;
      return;
    }

    console.log('Learnify: Response received:', data);
    appendBotHTML(data.reply_html || '<p>(No reply)</p>');
  } catch (e) {
    // remove typing
    const t = document.getElementById(typingId);
    if (t) t.parentNode.remove();
    console.log('Learnify: Network error:', e);
    appendBotHTML('<p>Network error. Please try again.</p>');
  }

  learnifyBusy = false;
}

// Attach "Copy to Learnify" behavior to question buttons
window.attachCopyToLearnify = function(selector = '.learnify-copy-btn') {
  console.log('Learnify: Attaching copy functionality to selector:', selector);

  // Ensure Learnify UI exists
  ensureLearnifyUI();

  // Find all buttons with the selector
  const buttons = document.querySelectorAll(selector);
  console.log('Learnify: Found', buttons.length, 'buttons with selector', selector);

  buttons.forEach((btn, index) => {
    console.log('Learnify: Attaching handler to button', index, btn);
    btn.addEventListener('click', function(e) {
      e.preventDefault();
      e.stopPropagation();

      const text = this.getAttribute('data-question') || '';
      console.log('Learnify: Button clicked, text:', text);

      if (!text) {
        console.log('Learnify: No text found on button');
        return;
      }

      // Open the chat
      const chat = document.getElementById('learnify-chat');
      console.log('Learnify: Chat element found:', !!chat);

      if (chat) {
        chat.classList.add('open');
        console.log('Learnify: Chat opened');

        const input = document.getElementById('learnify-text');
        console.log('Learnify: Input element found:', !!input);

        if (input) {
          input.value = text;
          input.focus();
          console.log('Learnify: Text set and input focused');
        } else {
          console.log('Learnify: Input element not found');
        }
      } else {
        console.log('Learnify: Chat element not found');
        // Try to create it
        ensureLearnifyUI();
        const retryChat = document.getElementById('learnify-chat');
        if (retryChat) {
          retryChat.classList.add('open');
          const input = document.getElementById('learnify-text');
          if (input) {
            input.value = text;
            input.focus();
          }
        }
      }
    });
  });
};

window.ensureLearnifyUI = ensureLearnifyUI;

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', function() {
  console.log('Learnify: DOM loaded, initializing...');
  ensureLearnifyUI();

  // Also add fallback onclick to FAB if it exists
  setTimeout(function() {
    const fab = document.getElementById('learnify-fab');
    if (fab && !fab.onclick) {
      fab.onclick = function() {
        console.log('Learnify: FAB clicked (fallback)');
        const chat = document.getElementById('learnify-chat');
        if (chat) {
          console.log('Learnify: Fallback - toggling chat');
          const isOpen = chat.classList.contains('open') || chat.style.display === 'flex';

          if (isOpen) {
            chat.classList.remove('open');
            chat.style.display = 'none';
            console.log('Learnify: Chat closed via fallback');
          } else {
            chat.classList.add('open');
            chat.style.display = 'flex';
            console.log('Learnify: Chat opened via fallback');
          }
        } else {
          console.log('Learnify: Chat not found in fallback, recreating...');
          ensureLearnifyUI();
        }
      };
    }
  }, 1000);
});
