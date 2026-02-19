using System.Collections;
using System.Collections.Generic;
using System.Net.Sockets;
using System.Net;
using UnityEngine;
using System;
using System.Text;
using System.Threading;
using System.Collections.Concurrent;

/// <summary>
/// Manages TCP socket connection with Python backend server
/// Handles bidirectional communication for slide control and gesture commands
/// </summary>
public class SocketConnection : MonoBehaviour {
    // Event for gesture index changes (legacy support)
    public event EventHandler<OnGestureChangedArgs> OnGestureChanged;
    public class OnGestureChangedArgs : EventArgs {
        public int gestureIndex;
    }

    [Header("Network Setting")]
    public string serverIP = "127.0.0.1";           // Python server IP address
    public int serverPort = 25001;                  // Python server port number
    private TcpClient client;                       // TCP client for connection

    private NetworkStream stream;                   // Network stream for data transmission
    private Thread receivedThread;                  // Background thread for receiving messages
    private bool isConnected = false;               // Connection status flag
    private ConcurrentQueue<ReceivedJsonMessage> incomingMessageUpdates = new ConcurrentQueue<ReceivedJsonMessage>();
    private const int MAX_TASK_COUNT = 100;         // Maximum queue size to prevent memory overflow

    private void Start() {
        // Establish connection to Python server
        ConnectToServer();

        // Start background thread for receiving messages
        receivedThread = new Thread(ReceiveMessageJson);
        receivedThread.IsBackground = true;
        receivedThread.Start();

        // Not needed anymore 
        // Subscribe to slide change events to notify Python server
       // SlideManager.Instance.OnCurrentSlideChanged += Instance_OnCurrentSlideChanged;
    }

    /*
    /// <summary>
    /// Event handler for slide changes - notifies Python server of current slide index
    /// </summary>
    private void Instance_OnCurrentSlideChanged(object sender, EventArgs e) {
        // Send current slide index to the python server
        SendMessageJson();
    }
    */

    /// <summary>
    /// Establishes TCP connection to Python server
    /// </summary>
    private void ConnectToServer() {
        try {
            client = new TcpClient(serverIP, serverPort);
            stream = client.GetStream();
            isConnected = true;
            Debug.Log("Successfully connected to the Python server.");
        } catch (SocketException e) {
            Debug.Log("Socket error: " + e.Message);
        }
    }

    /*
    /// <summary>
    /// Message structure for sending slide index to Python server
    /// </summary>
    [Serializable]
    public class SlideMessageToSend {
        public string type;         // Message type identifier
        public int slide_index;     // Current slide index
    }

    /// <summary>
    /// Sends current slide index to Python server in JSON format with length prefix
    /// </summary>
    private void SendMessageJson() {
        if (stream != null && stream.CanWrite) {
            try {
                int currentSlideIndex = SlideManager.Instance.GetCurrentSlideIndex();

                // Create JSON payload
                SlideMessageToSend payload = new SlideMessageToSend {
                    type = "slide_index",
                    slide_index = currentSlideIndex
                };
                string jsonMessage = JsonUtility.ToJson(payload);
                byte[] messageBytes = Encoding.UTF8.GetBytes(jsonMessage);

                // Add 4-byte length prefix (big endian)
                byte[] lengthPrefix = BitConverter.GetBytes(IPAddress.HostToNetworkOrder(messageBytes.Length));
                byte[] fullMessage = new byte[4 + messageBytes.Length];
                Buffer.BlockCopy(lengthPrefix, 0, fullMessage, 0, 4);
                Buffer.BlockCopy(messageBytes, 0, fullMessage, 4, messageBytes.Length);

                // Send complete message
                stream.Write(fullMessage, 0, fullMessage.Length);
                Debug.Log($"[Unity → Python] Sent slide_index JSON: {jsonMessage}");
            } catch (Exception ex) {
                Debug.LogError("Error sending JSON: " + ex.Message);
            }
        }
    }
    */

    /// <summary>
    /// Background thread method for receiving JSON messages from Python server
    /// Messages are prefixed with 4-byte length header
    /// </summary>
    private void ReceiveMessageJson() {
        try {
            while (isConnected) {
                if (stream != null && stream.DataAvailable) {
                    // Read 4-byte header for message length
                    byte[] headerBuffer = new byte[4];
                    stream.Read(headerBuffer, 0, 4);

                    // Convert from network byte order to get message length
                    int messageLength = IPAddress.NetworkToHostOrder(BitConverter.ToInt32(headerBuffer, 0));

                    // Read the actual message content
                    byte[] messageBuffer = new byte[messageLength];
                    int totalRead = 0;
                    while (totalRead < messageLength) {
                        int bytesRead = stream.Read(messageBuffer, totalRead, messageLength - totalRead);
                        if (bytesRead == 0)
                            break; // Connection closed
                        totalRead += bytesRead;
                    }

                    // Convert bytes to string and process
                    string messageString = Encoding.UTF8.GetString(messageBuffer);
                    DecodeReceivedJson(messageString);
                }
                Thread.Sleep(10); // Prevent CPU spinning
            }
        } catch (Exception ex) {
            Debug.LogError("ReceiveMessage Exception: " + ex.Message);
        }
    }

    /// <summary>
    /// Message structure for receiving commands from Python server
    /// </summary>
    [Serializable]
    public class ReceivedJsonMessage {
        public int slide_index;                 // Target slide index
        public string video_id;                // Video ID for gesture playback (e.g., "v039")
       // public string gesture_context_cue;  // a short context 
        public string gesture_region_cue;      // Keywords/text to be emphasized with gesture
    }

    /// <summary>
    /// Parses received JSON message and adds to processing queue
    /// Implements queue size limit to prevent memory overflow
    /// </summary>
    private void DecodeReceivedJson(string messageString) {
        try {
            ReceivedJsonMessage messageReceived = JsonUtility.FromJson<ReceivedJsonMessage>(messageString);

            // Prevent message queue overload
            if (incomingMessageUpdates.Count < MAX_TASK_COUNT) {
                incomingMessageUpdates.Enqueue(messageReceived);
                Debug.Log($"slide_index {messageReceived.slide_index}, video_id {messageReceived.video_id}, gesture_region_cue: '{messageReceived.gesture_region_cue}'");
            } else {
                Debug.LogWarning("Message queue is full, dropping message to prevent memory overflow");
            }
        } catch (Exception ex) {
            Debug.LogError("DecodeJson failed: " + ex.Message);
        }
    }

    /// <summary>
    /// Cleanup network resources when component is destroyed
    /// </summary>
    private void OnDestroy() {
        if (stream != null)
            stream.Close();
        if (client != null)
            client.Close();
        isConnected = false;
    }

    /// <summary>
    /// Main thread update loop - processes incoming messages from queue
    /// Updates slide manager, triggers gesture playback, and updates gesture cue text
    /// </summary>
    private void Update() {
        // Process all queued messages from Python server
        while (incomingMessageUpdates.TryDequeue(out ReceivedJsonMessage msg)) {
            // Update slide display
            SlideManager.Instance.SetSlide(msg.slide_index);

            // Update gesture region cue text
            if (!string.IsNullOrEmpty(msg.gesture_region_cue)) {
                SlideManager.Instance.SetGestureRegionCue(msg.gesture_region_cue);
            }

            // Handle gesture functionality using video_id
            if (!string.IsNullOrEmpty(msg.video_id)) {
                GesturePlayer gesturePlayer = FindObjectOfType<GesturePlayer>();
                if (gesturePlayer != null) {
                    gesturePlayer.PlayGestureByVideoId(msg.video_id);
                }
            }

            Debug.Log($"[Unity] Updated → Slide: {msg.slide_index}, Video ID: {msg.video_id}, Gesture Cue: '{msg.gesture_region_cue}'");
        }
    }

    /// <summary>
    /// Returns current connection status
    /// </summary>
    /// <returns>True if connected to Python server, false otherwise</returns>
    public bool IsConnected() {
        return isConnected;
    }
}