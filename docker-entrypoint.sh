#!/bin/bash

# Clean up any leftover lock files from previous runs
rm -f /tmp/.X99-lock

# Start Xvfb (Virtual Framebuffer) in the background
echo "Starting Xvfb on display :99 with resolution ${RESOLUTION}..."
Xvfb :99 -screen 0 ${RESOLUTION} &
XVFB_PID=$!

# Wait for Xvfb to start
sleep 1

# Start Fluxbox Window Manager
echo "Starting Fluxbox window manager..."
DISPLAY=:99 fluxbox &
FLUXBOX_PID=$!

# Start x11vnc server
echo "Starting x11vnc..."
x11vnc -display :99 -forever -shared -nopw -listen localhost -xkb &
VNC_PID=$!

# Start websockify proxy for noVNC (WebSocket -> VNC)
echo "Starting websockify on port 8080..."
websockify --web=/usr/share/novnc 8080 localhost:5900 &
WEBSOCKIFY_PID=$!

# Set DISPLAY variable for the main application
export DISPLAY=:99

# Run the YouTube Downloader application
echo "Starting YouTube Downloader application..."
python main.py

# When python app exits, terminate all background processes
echo "Shutting down services..."
kill $WEBSOCKIFY_PID $VNC_PID $FLUXBOX_PID $XVFB_PID
wait
