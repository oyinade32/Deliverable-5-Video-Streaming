
from random import randint
import sys
import traceback
import threading
import socket

from VideoStream import VideoStream
from RtpPacket import RtpPacket


class ServerWorker:
    SETUP = 'SETUP'
    PLAY = 'PLAY'
    PAUSE = 'PAUSE'
    TEARDOWN = 'TEARDOWN'

    INIT = 0
    READY = 1
    PLAYING = 2

    OK_200 = 0
    FILE_NOT_FOUND_404 = 1
    CON_ERR_500 = 2

    def __init__(self, clientInfo):
        self.clientInfo = clientInfo
        self.state = self.INIT

    def run(self):
        threading.Thread(target=self.recvRtspRequest).start()

    def recvRtspRequest(self):
        """Receive RTSP requests from the client."""
        connSocket = self.clientInfo['rtspSocket'][0]

        while True:
            try:
                data = connSocket.recv(256)

                if not data:
                    break

                decodedData = data.decode("utf-8")
                print("Data received:\n" + decodedData)

                self.processRtspRequest(decodedData)

            except OSError:
                break
            except Exception as e:
                print("RTSP Receiving Error:", repr(e))
                traceback.print_exc()
                break

    def processRtspRequest(self, data):
        """Process RTSP requests sent from the client."""
        request = data.split('\n')
        line1 = request[0].split(' ')

        requestType = line1[0]
        filename = line1[1]

        seq = request[1].split(' ')

        # Process SETUP request
        if requestType == self.SETUP:
            if self.state == self.INIT:
                print("Processing SETUP\n")

                try:
                    self.clientInfo['videoStream'] = VideoStream(filename)
                except IOError:
                    self.replyRtsp(self.FILE_NOT_FOUND_404, seq[1])
                    return

                self.state = self.READY

                # Generate a randomized RTSP session ID
                self.clientInfo['session'] = randint(100000, 999999)

                # Send RTSP reply
                self.replyRtsp(self.OK_200, seq[1])

                # Get the RTP/UDP client port
                transportLine = request[2]
                self.clientInfo['rtpPort'] = transportLine.split('=')[1].strip()

        # Process PLAY request
        elif requestType == self.PLAY:
            if self.state == self.READY:
                print("Processing PLAY\n")

                self.state = self.PLAYING

                # Create a socket for RTP/UDP
                self.clientInfo['rtpSocket'] = socket.socket(
                    socket.AF_INET,
                    socket.SOCK_DGRAM
                )

                self.replyRtsp(self.OK_200, seq[1])

                # Create a new thread to send RTP packets
                self.clientInfo['event'] = threading.Event()

                self.clientInfo['worker'] = threading.Thread(
                    target=self.sendRtp
                )

                self.clientInfo['worker'].start()

        # Process PAUSE request
        elif requestType == self.PAUSE:
            if self.state == self.PLAYING:
                print("Processing PAUSE\n")

                self.state = self.READY

                self.clientInfo['event'].set()

                self.replyRtsp(self.OK_200, seq[1])

        # Process TEARDOWN request
        elif requestType == self.TEARDOWN:
            print("Processing TEARDOWN\n")

            if 'event' in self.clientInfo:
                self.clientInfo['event'].set()

            self.replyRtsp(self.OK_200, seq[1])

            if 'rtpSocket' in self.clientInfo:
                self.clientInfo['rtpSocket'].close()

            self.clientInfo['rtspSocket'][0].close()

    def sendRtp(self):
        """Send RTP packets over UDP."""
        while True:
            self.clientInfo['event'].wait(0.05)

            if self.clientInfo['event'].is_set():
                break

            data = self.clientInfo['videoStream'].nextFrame()

            if data:
                frameNumber = self.clientInfo['videoStream'].frameNbr()

                try:
                    address = self.clientInfo['rtspSocket'][1][0]
                    port = int(self.clientInfo['rtpPort'])

                    packet = self.makeRtp(data, frameNumber)

                    print(
                         "Sending frame:", frameNumber,
                         "| Frame size:", len(data),
                         "| RTP packet size:", len(packet)
                        )
                    self.clientInfo['rtpSocket'].sendto(
                        packet,
                        (address, port)
                    )
                    
                except Exception as e:
                    print("RTP Sending Error:", repr(e))
                    traceback.print_exc()
                    break

    def makeRtp(self, payload, frameNbr):
        """RTP-packetize the video data."""
        version = 2
        padding = 0
        extension = 0
        cc = 0
        marker = 0
        pt = 26
        seqnum = frameNbr
        ssrc = 0

        rtpPacket = RtpPacket()

        rtpPacket.encode(
            version,
            padding,
            extension,
            cc,
            seqnum,
            marker,
            pt,
            ssrc,
            payload
        )

        return rtpPacket.getPacket()

    def replyRtsp(self, code, seq):
        """Send RTSP reply to the client."""
        if code == self.OK_200:
            reply = (
                'RTSP/1.0 200 OK\n'
                'CSeq: ' + seq + '\n'
                'Session: ' + str(self.clientInfo['session'])
            )

            connSocket = self.clientInfo['rtspSocket'][0]
            connSocket.send(reply.encode())
            print("SENDING RTSP REPLY:", repr(reply))

        elif code == self.FILE_NOT_FOUND_404:
            print("404 NOT FOUND")

        elif code == self.CON_ERR_500:
            print("500 CONNECTION ERROR")
