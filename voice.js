document.addEventListener("DOMContentLoaded", function () {

    const micButton = document.getElementById("mic-button");
    const voiceStatus = document.getElementById("voice-status");
    const voiceResponse = document.getElementById("voice-response");

    if (!micButton) {
        console.log("Microphone button not found");
        return;
    }

    const SpeechRecognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;

    if (!SpeechRecognition) {

        voiceStatus.innerText =
            "❌ Speech recognition is not supported.";

        return;
    }

    const recognition = new SpeechRecognition();

    // Use en-US for better browser compatibility
    recognition.lang = "en-US";

    recognition.continuous = false;

    recognition.interimResults = false;

    recognition.maxAlternatives = 1;


    // =====================================
    // MICROPHONE CLICK
    // =====================================

    micButton.addEventListener("click", function () {

        console.log("Microphone clicked");

        voiceStatus.innerText =
            "🎙️ Listening... Speak now";

        micButton.innerText = "🔴";

        try {

            recognition.start();

        } catch (error) {

            console.log(
                "Recognition start error:",
                error
            );

        }

    });


    // =====================================
    // RESULT
    // =====================================

    recognition.onresult = function (event) {

        const text =
            event.results[0][0].transcript;

        console.log(
            "Recognized:",
            text
        );

        voiceStatus.innerText =
            "You said: " + text;

        micButton.innerText = "🎙️";

        sendToAI(text);

    };


    // =====================================
    // START
    // =====================================

    recognition.onstart = function () {

        console.log(
            "Speech recognition started"
        );

        voiceStatus.innerText =
            "🎙️ Listening...";

    };


    // =====================================
    // END
    // =====================================

    recognition.onend = function () {

        console.log(
            "Speech recognition ended"
        );

        micButton.innerText = "🎙️";

    };


    // =====================================
    // ERROR
    // =====================================

    recognition.onerror = function (event) {

        console.log(
            "Speech recognition error:",
            event.error
        );

        micButton.innerText = "🎙️";


        if (event.error === "network") {

            voiceStatus.innerText =
                "❌ Browser speech service unavailable. Try Google Chrome.";

        }

        else if (event.error === "not-allowed") {

            voiceStatus.innerText =
                "❌ Microphone permission denied.";

        }

        else if (event.error === "no-speech") {

            voiceStatus.innerText =
                "❌ No speech detected. Please try again.";

        }

        else {

            voiceStatus.innerText =
                "❌ Voice error: " +
                event.error;

        }

    };


    // =====================================
    // SEND TO FLASK
    // =====================================

    async function sendToAI(text) {

        voiceStatus.innerText =
            "🤖 AI is processing...";


        try {

            const response = await fetch(
                "/voice-assistant",
                {
                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
                    },

                    body: JSON.stringify({
                        message: text
                    })
                }
            );


            if (!response.ok) {

                throw new Error(
                    "Flask returned " +
                    response.status
                );

            }


            const data =
                await response.json();


            console.log(
                "AI:",
                data.reply
            );


            voiceResponse.innerText =
                data.reply;


            voiceStatus.innerText =
                "✅ AI response received";


            speak(data.reply);

        }

        catch (error) {

            console.error(
                "Flask error:",
                error
            );

            voiceStatus.innerText =
                "❌ Flask connection error.";

        }

    }


    // =====================================
    // TEXT TO SPEECH
    // =====================================

    function speak(text) {

        if (!("speechSynthesis" in window)) {

            return;
        }

        window.speechSynthesis.cancel();


        const speech =
            new SpeechSynthesisUtterance(
                text
            );


        speech.lang =
            "en-IN";


        speech.rate =
            0.9;


        speech.pitch =
            1;


        window.speechSynthesis.speak(
            speech
        );

    }

});