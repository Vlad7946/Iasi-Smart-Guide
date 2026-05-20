export class ChatInput extends HTMLElement {
    connectedCallback() {
        // Parent (chat-area / transport-guide / exhibitions-guide) often disconnects and
        // re-appends this node; rebuild UI so we never stack duplicate forms or stale markup.
        this.replaceChildren();

        let templateId = "chat-input-template";
        if (this.closest("transport-guide")) {
            templateId = "transport-chat-input-template";
        } else if (this.closest("exhibitions-guide")) {
            templateId = "exhibitions-chat-input-template";
        }

        let template = document.getElementById(templateId);
        if (!template) {
            template = document.getElementById("chat-input-template");
        }
        if (!template) {
            console.error(`ChatInput template missing (${templateId}, fallback chat-input-template)`);
            return;
        }

        const clone = template.content.cloneNode(true);
        this.appendChild(clone);
        const form = this.querySelector("form");
        const input = this.querySelector("input");
        if (!form || !input) {
            console.error("ChatInput: form or input missing after template clone");
            return;
        }

        if (this.closest("transport-guide")) {
            input.placeholder = "Ask me about routes, fares, or schedules...";
        } else if (this.closest("exhibitions-guide")) {
            input.placeholder = "Ask about an exhibition — title, dates, museum, or year...";
        }
        const voiceButton = this.querySelector("#voiceButton");
        const supportsRecording = Boolean(navigator.mediaDevices?.getUserMedia && window.MediaRecorder);
        const SpeechRecognitionCtor = window.SpeechRecognition || window.webkitSpeechRecognition;
        const supportsBrowserSpeech = Boolean(SpeechRecognitionCtor);

        let mediaRecorder = null;
        let audioChunks = [];
        let isListening = false;
        let speechRecognition = null;
        let browserSpeechBuffer = "";
        let originalPlaceholder = input.placeholder;

        form.addEventListener("submit", (e) => {
            e.preventDefault();
            const value = input.value.trim();
            if (!value) return;
            this.dispatchEvent(new CustomEvent("chat-submit", {
                detail: value,
                bubbles: true,
                composed: true
            }));
            input.value = "";
        });

        if (!voiceButton) return;

        if (!supportsBrowserSpeech && !supportsRecording) {
            voiceButton.disabled = true;
            voiceButton.title = "Voice input is not supported in this browser";
            voiceButton.setAttribute("aria-label", "Voice input is not supported in this browser");
            return;
        }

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

        const applyTranscriptAndSend = (transcript) => {
            const t = (transcript || "").trim();
            input.value = t;
            if (t) {
                form.requestSubmit();
            } else {
                input.focus();
            }
        };

        const startBrowserSpeech = () => {
            if (!SpeechRecognitionCtor) return false;
            browserSpeechBuffer = "";
            const rec = new SpeechRecognitionCtor();
            speechRecognition = rec;
            rec.lang = "en-US";
            rec.continuous = true;
            rec.interimResults = false;
            rec.onresult = (ev) => {
                for (let i = ev.resultIndex; i < ev.results.length; i++) {
                    if (ev.results[i].isFinal) {
                        browserSpeechBuffer += ev.results[i][0].transcript;
                    }
                }
            };
            rec.onerror = (ev) => {
                if (ev.error === "no-speech" || ev.error === "aborted") return;
                console.warn("Speech recognition:", ev.error);
                if (ev.error === "not-allowed") {
                    voiceButton.title = "Microphone permission is blocked";
                }
            };
            rec.onend = () => {
                speechRecognition = null;
                setListeningState(false);
                applyTranscriptAndSend(browserSpeechBuffer);
                browserSpeechBuffer = "";
            };
            try {
                rec.start();
                setListeningState(true);
                return true;
            } catch (err) {
                console.warn("Speech recognition could not start", err);
                speechRecognition = null;
                setListeningState(false);
                return false;
            }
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

                const transcript = (data.transcript || "").trim();
                applyTranscriptAndSend(transcript);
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

        voiceButton.addEventListener("click", async () => {
            if (isListening) {
                if (speechRecognition) {
                    try {
                        speechRecognition.stop();
                    } catch (_) { /* ignore */ }
                    return;
                }
                if (mediaRecorder && mediaRecorder.state === "recording") {
                    mediaRecorder.stop();
                }
                return;
            }

            if (supportsBrowserSpeech && startBrowserSpeech()) {
                return;
            }

            if (!supportsRecording) {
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

                mediaRecorder.start(250);
                setListeningState(true);
            } catch (err) {
                console.warn("Audio recording could not start", err);
                setListeningState(false);
                voiceButton.title = "Microphone permission is blocked";
            }
        });
    }
}
customElements.define("chat-input", ChatInput);
