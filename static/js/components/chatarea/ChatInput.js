export class ChatInput extends HTMLElement {
    connectedCallback() {
        // Determine which template to use based on parent element
        let templateId = "chat-input-template";
        
        if (this.closest("transport-guide")) {
            templateId = "transport-chat-input-template";
        } else if (this.closest("exhibitions-guide")) {
            templateId = "exhibitions-chat-input-template";
        }
        
        const template = document.getElementById(templateId);
        if (!template) {
            console.error(`ChatInput template ${templateId} missing`);
            return;
        }
        const clone = template.content.cloneNode(true);
        this.appendChild(clone);
        const form = this.querySelector("form");
        const input = this.querySelector("input");
        const voiceButton = this.querySelector("#voiceButton");
        const supportsRecording = Boolean(navigator.mediaDevices?.getUserMedia && window.MediaRecorder);
        let mediaRecorder = null;
        let audioChunks = [];
        let isListening = false;
        let originalPlaceholder = input.placeholder;


        form.addEventListener("submit", (e) => {
            e.preventDefault();
            const value = input.value.trim();
            if (!value) return;
            this.dispatchEvent(new CustomEvent("chat-submit", {
                detail: value,
                bubbles: true
            }));
            input.value = "";
        });
         if (!voiceButton) return;

        if (!supportsRecording) {
            voiceButton.disabled = true;
            voiceButton.title = "Audio recording is not supported in this browser";
            voiceButton.setAttribute("aria-label", "Audio recording is not supported in this browser");
            return;

        }

        voiceButton.addEventListener("click", async () => {
            if (isListening) {
                mediaRecorder?.stop();
                return;
            }

            try {
                const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                const mimeType = getPreferredAudioMimeType();
                mediaRecorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
                audioChunks = [];

                mediaRecorder.addEventListener("dataavailable", (event) => {
                    if (event.data.size > 0) {
                        audioChunks.push(event.data);
                    }
                });

                mediaRecorder.addEventListener("stop", async () => {
                    stream.getTracks().forEach(track => track.stop());
                    await transcribeAudio();
                }, { once: true });

                mediaRecorder.start();
                setListeningState(true);
            } catch (err) {
                console.warn("Audio recording could not start", err);
                setListeningState(false);
                voiceButton.title = "Microphone permission is blocked";
            }

        });

        const setListeningState = (nextState) => {
            isListening = nextState;
            voiceButton.classList.toggle("is-listening", nextState);
            voiceButton.title = nextState ? "Stop voice input" : "Voice input";
            voiceButton.setAttribute("aria-label", nextState ? "Stop voice input" : "Voice input");
            input.placeholder = nextState ? "Listening..." : originalPlaceholder;
        };

        const setTranscribingState = (nextState) => {
            voiceButton.disabled = nextState;
            voiceButton.classList.toggle("is-transcribing", nextState);
            input.placeholder = nextState ? "Transcribing..." : originalPlaceholder;
        };

        const transcribeAudio = async () => {
            setListeningState(false);

            if (!audioChunks.length) return;

            setTranscribingState(true);

            try {
                const audioType = mediaRecorder?.mimeType || "audio/webm";
                const audioBlob = new Blob(audioChunks, { type: audioType });
                const formData = new FormData();
                formData.append("audio", audioBlob, `voice.${getAudioExtension(audioType)}`);
                const response = await fetch("/transcribe", {
                    method: "POST",
                    body: formData
                });
                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.error || "Transcription failed");
                }

                input.value = (data.transcript || "").trim();
                input.focus();
            } catch (err) {
                console.error(err);
                input.placeholder = "Voice transcription failed";
                setTimeout(() => {
                    input.placeholder = originalPlaceholder;
                }, 2500);
            } finally {
                setTranscribingState(false);
            }
        };

        const getPreferredAudioMimeType = () => {
            const candidates = [
                "audio/webm;codecs=opus",
                "audio/webm",
                "audio/mp4"
            ];

            return candidates.find(type => MediaRecorder.isTypeSupported(type)) || "";
        };

        const getAudioExtension = (mimeType) => {
            if (mimeType.includes("mp4")) return "mp4";
            if (mimeType.includes("ogg")) return "ogg";
            if (mimeType.includes("wav")) return "wav";
            return "webm";
        };
    }
}
customElements.define("chat-input", ChatInput);