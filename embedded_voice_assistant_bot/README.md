# Voice Assistant Bot for a Restaurant (Raspberry Pi 3 B+)

Undergraduate major project, BMS College of Engineering, Department of ECE, 2023-2024, guided by Dr. Lalitha S. Written up in an 87-page project report.

A bot that answers menu questions and takes orders by voice, running on a Raspberry Pi 3 B+.

## Build phases
Each phase was built and tested before the next.

1. **Text to text.** Menu stored as JSON and handled with pandas (cost, ingredients, spiciness, calories). A scikit-learn gradient boosting model, trained on a train/test split, supports budget-based recommendations.
2. **Text to speech.** A Keras intent classifier (two dense layers of 8 units with 0.5 dropout, softmax output, SGD with Nesterov momentum) works on a bag of stemmed words (NLTK Lancaster stemmer). Replies are spoken with gTTS.
3. **Speech to speech.** The `speech_recognition` library with Google's Web Speech API turns the customer's speech into text, with ambient-noise adjustment. The bot answers aloud, parses quantity and item from the order, shows the transcript and the running bill on screen, and totals the order.

## Engineering decisions (from the report)
- **Why a Raspberry Pi** rather than an Arduino or ARM microcontroller: enough processing power and memory, a full Linux OS, and Python library support for speech and machine learning.
- **Latency:** generating speech live added delay on long answers, so common responses were pre-generated and played back.
- **Remote setup:** the Pi was flashed with the Raspberry Pi Imager and accessed over SSH (PuTTY) and VNC.
- **Known limits:** needs an internet connection for the Google speech services, works on a fixed menu rather than open conversation, and noisy rooms reduce recognition accuracy.

## Results
The report states 99% accuracy for the text model answering customer enquiries. The report does not describe the test set, so treat it as the team's reported figure.

## Future work proposed
Integration with a billing machine for printed receipts, and UPI payments through a QR code or payment link.

## Stack
Python, TensorFlow/Keras, scikit-learn, pandas, NLTK, speech_recognition, gTTS, pydub, pyttsx3, Pygame, Raspberry Pi OS.
