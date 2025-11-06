import asyncio, os, tempfile
import httpx
import uuid
from pathlib import Path
from nicegui import ui, app,events
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Backend configuration
BACKEND_URL = "http://localhost:8800"
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

class ChatUI:
    def __init__(self):
        self.session_id = str(uuid.uuid4())
        self.chat_messages = []
        self.is_processing = False
        self.status_label = None
        self.chat_container = None
        self.input_field = None
        self.send_button = None
        self.upload_button = None
        
    def create_ui(self):
        """Build the main UI layout"""
        ui.add_head_html('''
            <style>
                .chat-message {
                    margin: 10px 0;
                    padding: 12px;
                    border-radius: 8px;
                    max-width: 80%;
                }
                .user-message {
                    background: #e3f2fd;
                    margin-left: auto;
                    text-align: right;
                }
                .assistant-message {
                    background: #f5f5f5;
                    margin-right: auto;
                }
                .status-indicator {
                    font-size: 0.9em;
                    color: #666;
                    font-style: italic;
                    padding: 5px 0;
                }
                .upload-area {
                    border: 2px dashed #ccc;
                    border-radius: 8px;
                    padding: 20px;
                    text-align: center;
                    margin: 10px 0;
                }
            </style>
        ''')
        
        with ui.column().classes('w-full max-w-4xl mx-auto p-4'):
            # Header
            with ui.row().classes('w-full items-center justify-between mb-4'):
                ui.label('📚 RAG Document Chatbot').classes('text-2xl font-bold')
                ui.label(f'Session: {self.session_id[:8]}...').classes('text-sm text-gray-500')
            
            # Upload section
            with ui.card().classes('w-full mb-4'):
                ui.label('Upload PDF Document').classes('text-lg font-semibold mb-2')
                
                with ui.row().classes('w-full items-center gap-2'):
                    self.upload_button = ui.upload(
                        on_upload=self.handle_upload,
                        auto_upload=True,
                        max_file_size=MAX_FILE_SIZE,
                        label='Choose PDF'
                    ).props('accept=".pdf"').classes('flex-grow')
                    
                ui.label('Upload a PDF to start asking questions about it').classes('text-sm text-gray-600')
            
            # Status indicator
            self.status_label = ui.label('').classes('status-indicator')
            
            # Chat container with scrolling
            with ui.card().classes('w-full flex-grow').style('height: 500px; overflow-y: auto;'):
                self.chat_container = ui.column().classes('w-full gap-2 p-4')
            
            # Input section
            with ui.row().classes('w-full gap-2 mt-4'):
                self.input_field = ui.input(
                    placeholder='Ask a question about your document...'
                ).classes('flex-grow').props('outlined')
                
                # Bind Enter key to send
                self.input_field.on('keydown.enter', self.send_message)
                
                self.send_button = ui.button(
                    'Send',
                    on_click=self.send_message,
                    icon='send'
                ).props('color=primary')
            
            # Initial welcome message (called after UI is ready)
            ui.timer(0.1, lambda: self.add_message('assistant', 
                '👋 Welcome! Upload a PDF document to get started. I\'ll analyze it and answer your questions based on its content.'), 
                once=True)
    
    async def handle_upload(self, e: events.UploadEventArguments):
        self.update_status('📤 Uploading document...')
        try:
            f = e.file  # <- NiceGUI 3.x style
            file_name = getattr(f, 'name', 'uploaded.pdf')

            # Get bytes (works for both SmallFileUpload and LargeFileUpload)
            file_bytes = None
            if hasattr(f, 'content') and f.content is not None:
                # Small uploads keep bytes in memory
                file_bytes = f.content if isinstance(f.content, (bytes, bytearray)) else f.content.read()
            else:
                # Large uploads: save to a temp file then read
                suffix = os.path.splitext(file_name)[1] or '.pdf'
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                    tmp_path = tmp.name
                save = getattr(f, 'save', None)
                if asyncio.iscoroutinefunction(save):
                    await save(tmp_path)
                else:
                    save(tmp_path)  # some versions expose sync save()
                with open(tmp_path, 'rb') as fp:
                    file_bytes = fp.read()
                os.remove(tmp_path)

            file_size = len(file_bytes)

            if not file_name.lower().endswith('.pdf'):
                self.update_status('❌ Error: Only PDF files are allowed', error=True)
                ui.notify('Only PDF files are allowed', type='negative'); return
            if file_size > MAX_FILE_SIZE:
                self.update_status('❌ Error: File too large (max 10MB)', error=True)
                ui.notify('File too large (max 10MB)', type='negative'); return

            self.update_status('🔍 Parsing and indexing document...')
            async with httpx.AsyncClient(timeout=60.0) as client:
                files = {'file': (file_name, file_bytes, 'application/pdf')}
                params = {'session_id': self.session_id}
                resp = await client.post(f'{BACKEND_URL}/upload', files=files, params=params)

            if resp.status_code == 200:
                data = resp.json()
                pages = data.get('pages', 0); chunks = data.get('chunks_ingested', 0)
                self.update_status(f'✅ Document uploaded: {pages} pages, {chunks} chunks indexed', success=True)
                self.add_message('assistant', f'📄 Successfully uploaded **{file_name}** ({pages} pages). Ask away!')
                ui.notify(f'Document uploaded successfully: {pages} pages', type='positive')
            else:
                try:
                    detail = resp.json().get('detail', 'Unknown error')
                except Exception:
                    detail = resp.text or 'Unknown error'
                self.update_status(f'❌ Upload failed: {detail}', error=True)
                ui.notify(f'Upload failed: {detail}', type='negative')

        except Exception as ex:
            logger.exception("Upload error")
            self.update_status(f'❌ Upload error: {ex}', error=True)
            ui.notify(f'Upload error: {ex}', type='negative')
    
    async def send_message(self):
        """Send user message and get streaming response"""
        if self.is_processing:
            return
        
        prompt = self.input_field.value.strip()
        if not prompt:
            return
        
        # Clear input and disable controls
        self.input_field.value = ''
        self.is_processing = True
        self.send_button.disable()
        self.input_field.disable()
        
        # Add user message
        self.add_message('user', prompt)
        
        # Update status
        self.update_status('🔍 Searching knowledge base...')
        
        # Create assistant message placeholder
        with self.chat_container:
            with ui.column().classes('chat-message assistant-message'):
                assistant_msg = ui.markdown('')

        response_text = ''
        try:
            self.update_status('✨ Generating response...')
            async with httpx.AsyncClient(timeout=120.0) as client:
                params = {'prompt': prompt, 'session_id': self.session_id, 'top_k': 4}
                async with client.stream('GET', f'{BACKEND_URL}/stream', params=params) as response:
                    if response.status_code != 200:
                        error_text = await response.aread()
                        raise Exception(f'Backend error: {error_text.decode()}')
                    async for chunk in response.aiter_text():
                        if chunk:
                            response_text += chunk
                            assistant_msg.set_content(response_text)
                            await asyncio.sleep(0.01)

            self.update_status('✅ Response complete', success=True)

        except httpx.TimeoutException:
            self.update_status('❌ Request timeout', error=True)
            assistant_msg.set_content('⚠️ Request timed out. Please try again.')
            ui.notify('Request timed out', type='negative')

        except Exception as ex:
            logger.exception("Generation error")
            self.update_status(f'❌ Error: {str(ex)}', error=True)
            assistant_msg.set_content(f'⚠️ An error occurred: {str(ex)}')
            ui.notify(f'Error: {str(ex)}', type='negative')
        finally:
            self.is_processing = False
            self.send_button.enable()
            self.input_field.enable()
    
    def add_message(self, role: str, content: str):
        """Add a message to the chat display"""
        with self.chat_container:
            if role == 'user':
                with ui.column().classes('chat-message user-message'):
                    ui.markdown(content)
            else:
                with ui.column().classes('chat-message assistant-message'):
                    ui.markdown(content)
    
    def update_status(self, text: str, success: bool = False, error: bool = False):
        """Update status indicator"""
        if error:
            self.status_label.set_text(f'{text}')
            self.status_label.classes('text-red-600', remove='text-green-600 text-gray-600')
        elif success:
            self.status_label.set_text(f'{text}')
            self.status_label.classes('text-green-600', remove='text-red-600 text-gray-600')
        else:
            self.status_label.set_text(text)
            self.status_label.classes('text-gray-600', remove='text-red-600 text-green-600')
        
        # Auto-clear success/info messages after 5 seconds
        if not error:
            async def clear_status():
                await asyncio.sleep(5)
                if self.status_label.text == text:  # Only clear if unchanged
                    self.status_label.set_text('')
            asyncio.create_task(clear_status())


# Create page
@ui.page('/')
def index():
    chat_ui = ChatUI()
    chat_ui.create_ui()

# Run the NiceGUI app
if __name__ in {'__main__', '__mp_main__'}:
    ui.run(
        title='RAG Document Chatbot',
        port=8080,
        reload=False,
        show=True
    )