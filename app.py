from flask import Flask, render_template, request, send_file, jsonify
import yt_dlp
import os
import re
import tempfile

app = Flask(__name__)

def sanitize_filename(title, max_length=50):
    title = re.sub(r'[<>:"/\\|?*]', '', title)
    title = title.encode('ascii', 'ignore').decode('ascii')
    title = ' '.join(title.split())
    if len(title) > max_length:
        title = title[:max_length].strip()
    return title or "video"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/download', methods=['POST'])
def download():
    data = request.json
    url = data.get('url')
    format_type = data.get('format', 'video')
    quality = data.get('quality', 'best')
    
    if not url:
        return jsonify({'error': 'No URL provided'}), 400
    
    # Create temp directory
    temp_dir = tempfile.mkdtemp()
    
    ydl_opts = {
        'outtmpl': os.path.join(temp_dir, '%(title).50s.%(ext)s'),
        'restrictfilenames': True,
    }
    
    if format_type == 'audio':
        ydl_opts.update({
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        })
    else:
        format_spec = f'best[height<={quality}]/best' if quality != 'best' else 'best'
        ydl_opts['format'] = format_spec
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            
            # Adjust filename for audio
            if format_type == 'audio':
                filename = filename.rsplit('.', 1)[0] + '.mp3'
            
            # Check if file exists
            if not os.path.exists(filename):
                # Try to find the file
                files = os.listdir(temp_dir)
                if files:
                    filename = os.path.join(temp_dir, files[0])
            
            safe_name = sanitize_filename(info.get('title', 'download')) + os.path.splitext(filename)[1]
            
            return send_file(
                filename,
                as_attachment=True,
                download_name=safe_name
            )
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)