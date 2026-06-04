# Use an official Python base image
FROM python:3.12-slim-bookworm

# Prevent Python from writing pyc files to disk and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DISPLAY=:99
ENV RESOLUTION=1280x800x24

# Install system dependencies
# - python3-tk is required for Tkinter/CustomTkinter
# - ffmpeg is required by yt-dlp to process, merge, and convert audio/video downloads
# - xvfb, x11vnc, fluxbox, novnc, websockify are required to run GUI in a virtual environment and stream via web browser
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3-tk \
    ffmpeg \
    xvfb \
    x11vnc \
    fluxbox \
    novnc \
    websockify \
    bash \
    && rm -rf /var/lib/apt/lists/*

# Create symbolic link for noVNC so going to root loads the VNC client directly
RUN ln -s /usr/share/novnc/vnc.html /usr/share/novnc/index.html

# Set working directory
WORKDIR /app

# Copy requirements file first to leverage Docker cache
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Ensure entrypoint script is executable
RUN chmod +x docker-entrypoint.sh

# Expose port 8080 for noVNC web interface
EXPOSE 8080

# Run entrypoint script
ENTRYPOINT ["./docker-entrypoint.sh"]
