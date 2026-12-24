
from tkinter import *
import tkinter.messagebox
from PIL import Image, ImageTk
import socket
import threading
import os

from RtpPacket import RtpPacket


CACHE_FILE_NAME = "cache-"
CACHE_FILE_EXT = ".jpg"


class Client:
    INIT = 0
    READY = 1
    PLAYING = 2

    SETUP = 0
    PLAY = 1
    PAUSE = 2
    TEARDOWN = 3

    def __init__(self, master, serveraddr, serverport, rtpport, filename):
        self.master = master
        self.master.protocol("WM_DELETE_WINDOW", self.handler)

        self.serverAddr = serveraddr
        self.serverPort = int(serverport)
        self.rtpPort = int(rtpport)
        self.fileName = filename

        self.state = self.INIT
        self.rtspSeq = 0
        self.sessionId = 0
        self.requestSent = -1
        self.teardownAcked = 0
        self.frameNbr = 0

        self.playEvent = threading.Event()

        self.createWidgets()
        self.connectToServer()

    def createWidgets(self):
        """Build the GUI."""

        self.setup = Button(
            self.master,
            width=20,
            padx=3,
            pady=3,
            text="Setup",
            command=self.setupMovie
        )
        self.setup.grid(row=1, column=0, padx=2, pady=2)

        self.start = Button(
            self.master,
            width=20,
            padx=3,
            pady=3,
            text="Play",
            command=self.playMovie
        )
        self.start.grid(row=1, column=1, padx=2, pady=2)

        self.pause = Button(
            self.master,
            width=20,
            padx=3,
            pady=3,
            text="Pause",
            command=self.pauseMovie
        )
        self.pause.grid(row=1, column=2, padx=2, pady=2)

        self.teardown = Button(
            self.master,
            width=20,
            padx=3,
            pady=3,
            text="Teardown",
            command=self.exitClient
        )
        self.teardown.grid(row=1, column=3, padx=2, pady=2)

        self.label = Label(self.master, height=19)
        self.label.grid(
            row=0,
            column=0,
            columnspan=4,
            sticky=W + E + N + S,
            padx=5,
            pady=5
        )

    def setupMovie(self):
        """Setup button handler."""

        if self.state == self.INIT:
            self.sendRtspRequest(self.SETUP)

    def exitClient(self):
        """Teardown button handler."""

        if self.state != self.INIT:
            self.sendRtspRequest(self.TEARDOWN)
        else:
            try:
                self.rtspSocket.close()
            except OSError:
                pass

        cacheFile = CACHE_FILE_NAME + str(self.sessionId) + CACHE_FILE_EXT

        if os.path.exists(cacheFile):
            os.remove(cacheFile)

        self.master.destroy()

    def pauseMovie(self):
        """Pause button handler."""

        if self.state == self.PLAYING:
            self.sendRtspRequest(self.PAUSE)

    def playMovie(self):
        """Play button handler."""

        if self.state == self.READY:
            self.playEvent.clear()

            threading.Thread(
                target=self.listenRtp,
                daemon=True
            ).start()

            self.sendRtspRequest(self.PLAY)

    def listenRtp(self):
        """Listen for incoming RTP packets."""

        while not self.playEvent.is_set():
            try:
                data = self.rtpSocket.recv(20480)

                if data:
                    rtpPacket = RtpPacket()
                    rtpPacket.decode(data)

                    currFrameNbr = rtpPacket.seqNum()

                    print("Current Seq Num: " + str(currFrameNbr))

                    if currFrameNbr > self.frameNbr:
                        self.frameNbr = currFrameNbr

                        imageFile = self.writeFrame(
                            rtpPacket.getPayload()
                        )

                        self.updateMovie(imageFile)

            except socket.timeout:
                continue

            except OSError:
                break

            except Exception as error:
                print("RTP receiving error:", error)
                break

        if self.teardownAcked == 1:
            try:
                self.rtpSocket.close()
            except OSError:
                pass

    def writeFrame(self, data):
        """Write received frame to a temporary image file."""

        cacheName = (
            CACHE_FILE_NAME
            + str(self.sessionId)
            + CACHE_FILE_EXT
        )

        with open(cacheName, "wb") as file:
            file.write(data)

        return cacheName

    def updateMovie(self, imageFile):
        """Display the received video frame."""

        photo = ImageTk.PhotoImage(Image.open(imageFile))

        self.label.configure(image=photo, height=288)
        self.label.image = photo

    def connectToServer(self):
        """Connect to the server using RTSP/TCP."""

        self.rtspSocket = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        )

        try:
            self.rtspSocket.connect(
                (self.serverAddr, self.serverPort)
            )

        except OSError:
            tkinter.messagebox.showwarning(
                "Connection Failed",
                "Connection to '%s' failed." % self.serverAddr
            )

    def sendRtspRequest(self, requestCode):
        """Send RTSP requests to the server."""

        if requestCode == self.SETUP and self.state == self.INIT:

            threading.Thread(
                target=self.recvRtspReply,
                daemon=True
            ).start()

            self.rtspSeq += 1

            request = (
                f"SETUP {self.fileName} RTSP/1.0\n"
                f"CSeq: {self.rtspSeq}\n"
                f"Transport: RTP/UDP; client_port= {self.rtpPort}\n"
            )

            self.requestSent = self.SETUP

        elif requestCode == self.PLAY and self.state == self.READY:

            self.rtspSeq += 1

            request = (
                f"PLAY {self.fileName} RTSP/1.0\n"
                f"CSeq: {self.rtspSeq}\n"
                f"Session: {self.sessionId}\n"
            )

            self.requestSent = self.PLAY

        elif requestCode == self.PAUSE and self.state == self.PLAYING:

            self.rtspSeq += 1

            request = (
                f"PAUSE {self.fileName} RTSP/1.0\n"
                f"CSeq: {self.rtspSeq}\n"
                f"Session: {self.sessionId}\n"
            )

            self.requestSent = self.PAUSE

        elif requestCode == self.TEARDOWN and self.state != self.INIT:

            self.rtspSeq += 1

            request = (
                f"TEARDOWN {self.fileName} RTSP/1.0\n"
                f"CSeq: {self.rtspSeq}\n"
                f"Session: {self.sessionId}\n"
            )

            self.requestSent = self.TEARDOWN

        else:
            return

        self.rtspSocket.send(request.encode("utf-8"))

        print("\nData sent:\n" + request)

    def recvRtspReply(self):
        """Receive RTSP replies from the server."""

        while True:
            try:
                reply = self.rtspSocket.recv(1024)
                print("RTSP REPLY RECEIVED:", repr(reply))


                if not reply:
                    break

                self.parseRtspReply(reply.decode("utf-8"))

                if self.requestSent == self.TEARDOWN:
                    self.rtspSocket.close()
                    break

            except OSError:
                break

    def parseRtspReply(self, data):
        """Parse RTSP replies from the server."""

        lines = data.split("\n")

        if len(lines) < 3:
            return

        seqNum = int(lines[1].split(" ")[1])

        if seqNum == self.rtspSeq:

            session = int(lines[2].split(" ")[1])

            if self.sessionId == 0:
                self.sessionId = session

            if self.sessionId == session:

                statusCode = int(lines[0].split(" ")[1])

                if statusCode == 200:

                    if self.requestSent == self.SETUP:

                           print("SETUP response accepted")
                           self.state = self.READY
                           print("Client state changed to READY")
                           self.openRtpPort()
                           print("RTP port opened successfully")

                    elif self.requestSent == self.PLAY:

                        self.state = self.PLAYING

                    elif self.requestSent == self.PAUSE:

                        self.state = self.READY
                        self.playEvent.set()

                    elif self.requestSent == self.TEARDOWN:

                        self.state = self.INIT
                        self.teardownAcked = 1
                        self.playEvent.set()

    def openRtpPort(self):
        """Open the UDP socket for receiving RTP packets."""

        self.rtpSocket = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM
        )

        self.rtpSocket.settimeout(0.5)

        try:
            self.rtpSocket.bind(("", self.rtpPort))

        except OSError:
            tkinter.messagebox.showwarning(
                "Unable to Bind",
                "Unable to bind PORT=%d" % self.rtpPort
            )

    def handler(self):
        """Handle closing the GUI window."""

        self.pauseMovie()

        if tkinter.messagebox.askokcancel(
            "Quit?",
            "Are you sure you want to quit?"
        ):
            self.exitClient()

        else:
            self.playMovie()
