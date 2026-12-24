Video Streaming Application Using RTSP and RTP

Project Overview

This project implements a video streaming application using the Real-Time Streaming Protocol (RTSP) and Real-time Transport Protocol (RTP).

The application uses a client-server architecture. The client controls video playback by sending RTSP requests to the server, while the server reads video frames from an MJPEG file and transmits them to the client using RTP over UDP.

The application supports video setup, playback, pause, resume, and teardown.

Technologies Used

Python 3

Socket Programming

RTSP (Real-Time Streaming Protocol)

RTP (Real-time Transport Protocol)

UDP (User Datagram Protocol)

Tkinter for the graphical user interface

Pillow for image processing and display

Project Structure

Deliverable-5-Video-Streaming/
│
├── Client.py
├── ClientLauncher.py
├── Server.py
├── ServerWorker.py
├── RtpPacket.py
├── VideoStream.py
├── movie.Mjpeg
└── README.md

How the Application Works

The application follows a client-server communication model.

The client sends a SETUP request to establish the RTSP session.

The server responds with a successful RTSP response and prepares the RTP connection.

The client sends a PLAY request to start video streaming.

The server reads video frames from movie.Mjpeg, encapsulates them in RTP packets, and sends them to the client using UDP.

The client receives the RTP packets, extracts the video frames, and displays the video.

The client can send PAUSE to temporarily stop playback.

The client can send PLAY again to resume playback.

The client sends TEARDOWN to terminate the RTSP session.

Requirements

Python 3 installed.

Pillow library installed.

All project files, including movie.Mjpeg, must be in the project directory.

Install Pillow if it is not already installed:

pip install Pillow

How to Run the Application

Step 1: Activate the virtual environment

source .venv/bin/activate

Step 2: Start the server

Open the first terminal in the project directory and run:

python3 Server.py 5544

Step 3: Start the client

Open a second terminal in the same project directory, activate the virtual environment, and run:

python3 ClientLauncher.py 127.0.0.1 5544 5004 movie.Mjpeg

Step 4: Control video playback

Use the graphical interface to:

Setup: Establish the RTSP connection.

Play: Start video streaming.

Pause: Temporarily stop video playback.

Teardown: End the RTSP session.

Protocols Used

RTSP

RTSP is used to control the video streaming session. The application implements the following RTSP methods:

SETUP

PLAY

PAUSE

TEARDOWN

RTP

RTP is used to transport video frames from the server to the client. Each RTP packet contains a header and a video frame payload.

UDP

UDP provides the transport mechanism for sending RTP packets between the server and client.

Testing

The application was tested locally using two separate terminal windows.

The following functionalities were verified:

Successful RTSP connection setup.

Successful video playback.

RTP packet transmission and reception.

Video display on the client interface.

Successful pause and resume operations.

Successful RTSP session teardown.

The application successfully streamed all 500 video frames during testing.

Author

Oyinade O. Olukoya

Project: Deliverable 5 – Video Streaming with RTSP and RTP