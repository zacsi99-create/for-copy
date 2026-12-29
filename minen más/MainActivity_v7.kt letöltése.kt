package hu.schmiedt.englishpartner

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.speech.tts.Voice
import android.text.InputType
import android.view.View
import android.widget.*
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale
import kotlin.concurrent.thread

class MainActivity : Activity(), TextToSpeech.OnInitListener {
    private val prefs by lazy { getSharedPreferences("learning", MODE_PRIVATE) }
    private val mainHandler = Handler(Looper.getMainLooper())
    private lateinit var access: EditText
    private lateinit var status: TextView
    private lateinit var pending: TextView
    private lateinit var transcript: TextView
    private lateinit var stats: TextView
    private lateinit var topic: Spinner
    private lateinit var voiceChoice: Spinner
    private lateinit var pauseChoice: SeekBar
    private lateinit var pauseText: TextView
    private lateinit var automatic: CheckBox
    private var tts: TextToSpeech? = null
    private var recognizer: SpeechRecognizer? = null
    private var voices: List<Voice> = emptyList()
    private var speed = 0.9f
    private var level = 2
    private var turns = 0
    private var notes = ""
    private var busy = false
    private var listening = false
    private var manualStop = false
    private var generation = 0
    private var lastSpeechTime = 0L
    private var pauseMillis = 4000L
    private val parts = mutableListOf<String>()
    private val history = ArrayDeque<Pair<String, String>>()
    private var timer: Runnable? = null
    private val levels = listOf("A1", "A2", "B1", "B2", "C1", "C2")
    private val endpoint = "https://glowing-arithmetic-e9e617-8hgf.netlify.app/.netlify/functions/chat"

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        level = prefs.getInt("difficulty", 2).coerceIn(1, 6)
        turns = prefs.getInt("turns", 0)
        notes = prefs.getString("notes", "") ?: ""
        speed = prefs.getFloat("tts_speed", 0.9f).coerceIn(0.7f, 1.2f)
        pauseMillis = prefs.getLong("pause_ms", 4000L).coerceIn(3000L, 8000L)
        val scroll = ScrollView(this)
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(24, 22, 24, 24)
            setBackgroundColor(Color.rgb(239, 245, 251))
        }
        scroll.addView(box)
        setContentView(scroll)
        fun text(s: String, size: Float = 16f): TextView = TextView(this).apply {
            this.text = s; textSize = size; setPadding(0, 6, 0, 6)
        }
        fun button(s: String, action: () -> Unit) {
            box.addView(Button(this).apply { text = s; setOnClickListener { action() } })
        }
        box.addView(text("English Partner AI v7", 25f))
        access = EditText(this).apply {
            hint = "Privát Netlify hozzáférési kód"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
            isSingleLine = true
        }
        box.addView(access)
        topic = Spinner(this).apply {
            adapter = ArrayAdapter(this@MainActivity, android.R.layout.simple_spinner_dropdown_item,
                listOf("Hétköznapok", "Utazás", "Munka és pénzügyek"))
        }
        box.addView(topic)
        automatic = CheckBox(this).apply {
            text = "Automatikus küldés beszédszünet után"
            isChecked = prefs.getBoolean("auto_send", true)
            setOnCheckedChangeListener { _, checked ->
                prefs.edit().putBoolean("auto_send", checked).apply()
                if (checked) scheduleAutoSend() else cancelTimer()
            }
        }
        box.addView(automatic)
        pauseText = text("")
        box.addView(pauseText)
        pauseChoice = SeekBar(this).apply { max = 5; progress = (pauseMillis / 1000 - 3).toInt() }
        box.addView(pauseChoice)
        pauseChoice.setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
            override fun onProgressChanged(bar: SeekBar?, progress: Int, fromUser: Boolean) {
                pauseMillis = (progress + 3) * 1000L
                pauseText.text = "Várakozás: ${progress + 3} másodperc (3–8 mp)"
                if (fromUser) { prefs.edit().putLong("pause_ms", pauseMillis).apply(); scheduleAutoSend() }
            }
            override fun onStartTrackingTouch(bar: SeekBar?) {}
            override fun onStopTrackingTouch(bar: SeekBar?) {}
        })
        pauseText.text = "Várakozás: ${pauseMillis / 1000} másodperc (3–8 mp)"
        button("Beszélek / folytatom") { startListening() }
        pending = text("Még nincs rögzített mondat.")
        box.addView(pending)
        button("Befejeztem – küldés") { finishSpeaking() }
        button("Elmondott szöveg törlése") { clearPending() }
        box.addView(text("Android TTS: angol hang"))
        voiceChoice = Spinner(this)
        box.addView(voiceChoice)
        voiceChoice.onItemSelectedListener = object : android.widget.AdapterView.OnItemSelectedListener {
            override fun onNothingSelected(parent: android.widget.AdapterView<*>?) {}
            override fun onItemSelected(parent: android.widget.AdapterView<*>?, view: View?, position: Int, id: Long) {
                val voice = voices.getOrNull(position) ?: return
                tts?.voice = voice
                prefs.edit().putString("tts_voice", voice.name).apply()
            }
        }
        val speedLabel = text("")
        box.addView(speedLabel)
        val speedBar = SeekBar(this).apply { max = 50; progress = ((speed - 0.7f) * 100).toInt().coerceIn(0, 50) }
        box.addView(speedBar)
        speedBar.setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
            override fun onProgressChanged(bar: SeekBar?, progress: Int, fromUser: Boolean) {
                speed = 0.7f + progress / 100f
                speedLabel.text = "Beszédsebesség: %.2f×".format(Locale.US, speed)
                tts?.setSpeechRate(speed)
                if (fromUser) prefs.edit().putFloat("tts_speed", speed).apply()
            }
            override fun onStartTrackingTouch(bar: SeekBar?) {}
            override fun onStopTrackingTouch(bar: SeekBar?) {}
        })
        speedLabel.text = "Beszédsebesség: %.2f×".format(Locale.US, speed)
        button("Hangpróba") { speak("Hello! Let's practice English together.") }
        button("Hang leállítása") { tts?.stop() }
        button("Beszélgetés törlése") {
            clearPending(); history.clear(); transcript.text = ""; status.text = "Beszélgetés törölve."
        }
        status = text("Készen áll.")
        box.addView(status)
        stats = text("")
        box.addView(stats)
        transcript = text("")
        box.addView(transcript)
        box.addView(text("A telefon beszédfelismerője rövid szünetnél is lezárhat egy szakaszt. Az alkalmazás ezeket gyűjti, és az utolsó beszédtől számított idő után küldi. A Befejeztem gomb bármikor használható.", 12f))
        updateStats()
        tts = TextToSpeech(this, this)
    }

    override fun onInit(code: Int) {
        if (code != TextToSpeech.SUCCESS) { status.text = "Az Android TTS nem indult."; return }
        val engine = tts ?: return
        engine.language = Locale.US
        engine.setSpeechRate(speed)
        voices = (engine.voices ?: emptySet()).filter { it.locale.language == "en" && !it.isNetworkConnectionRequired }
            .sortedWith(compareBy({ it.locale.toLanguageTag() }, { it.name }))
        if (voices.isEmpty()) {
            voiceChoice.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item, listOf("Alapértelmezett angol hang"))
        } else {
            voiceChoice.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item,
                voices.map { "${it.locale.toLanguageTag()} • ${it.name}" })
            val selected = voices.indexOfFirst { it.name == prefs.getString("tts_voice", "") }.let { if (it < 0) 0 else it }
            voiceChoice.setSelection(selected)
            engine.voice = voices[selected]
        }
    }
    private fun speak(s: String) { tts?.apply { setSpeechRate(speed); speak(s, TextToSpeech.QUEUE_FLUSH, null, "english") } }
    private fun updateStats() {
        val month = java.text.SimpleDateFormat("yyyy-MM", Locale.US).format(java.util.Date())
        stats.text = "Gyakorlási nehézség: ${levels[level - 1]} (becslés) • $turns válasz • havi token: ${prefs.getLong("tokens_$month", 0)}"
    }
    private fun updatePending() {
        pending.text = if (parts.isEmpty()) "Még nincs rögzített mondat." else "Eddig elmondtad:\n${parts.joinToString(" ")}"
    }
    private fun cancelTimer() { timer?.let { mainHandler.removeCallbacks(it) }; timer = null }
    private fun scheduleAutoSend() {
        cancelTimer()
        if (!automatic.isChecked || parts.isEmpty() || busy) return
        val expected = generation
        val task = object : Runnable {
            override fun run() {
                if (expected != generation || busy || parts.isEmpty() || !automatic.isChecked) return
                val remaining = pauseMillis - (System.currentTimeMillis() - lastSpeechTime)
                if (remaining > 0) mainHandler.postDelayed(this, remaining)
                else finishSpeaking()
            }
        }
        timer = task
        mainHandler.postDelayed(task, pauseMillis)
    }
    private fun clearPending() {
        generation++
        cancelTimer()
        manualStop = true
        listening = false
        recognizer?.cancel()
        parts.clear()
        updatePending()
    }
    private fun startListening() {
        if (busy || listening) return
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), 21); return
        }
        if (!SpeechRecognizer.isRecognitionAvailable(this)) { status.text = "Nincs elérhető Android beszédfelismerő."; return }
        tts?.stop()
        cancelTimer()
        manualStop = false
        recognizer?.destroy()
        val speech = SpeechRecognizer.createSpeechRecognizer(this)
        recognizer = speech
        val session = ++generation
        speech.setRecognitionListener(object : RecognitionListener {
            override fun onReadyForSpeech(params: Bundle?) { status.text = "Hallgatlak..." }
            override fun onBeginningOfSpeech() { lastSpeechTime = System.currentTimeMillis() }
            override fun onRmsChanged(rmsdB: Float) {}
            override fun onBufferReceived(buffer: ByteArray?) {}
            override fun onEndOfSpeech() { status.text = "Feldolgozás..." }
            override fun onError(error: Int) {
                if (session != generation || manualStop) return
                listening = false
                status.text = if (parts.isEmpty()) "Nem sikerült felismerni. Próbáld újra." else "Szünet. Folytathatod a beszédet."
                scheduleAutoSend()
            }
            override fun onResults(results: Bundle?) {
                if (session != generation || manualStop) return
                listening = false
                val phrase = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()?.trim()
                if (!phrase.isNullOrBlank()) {
                    parts.add(phrase)
                    lastSpeechTime = System.currentTimeMillis()
                    updatePending()
                    status.text = "Folytathatod. Automatikus küldés szünet után, vagy Befejeztem."
                }
                scheduleAutoSend()
            }
            override fun onPartialResults(partialResults: Bundle?) {}
            override fun onEvent(eventType: Int, params: Bundle?) {}
        })
        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, "en-US")
            putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
        }
        listening = true
        try { speech.startListening(intent) } catch (e: Exception) { listening = false; status.text = "Mikrofonhiba: ${e.message}" }
    }
    private fun finishSpeaking() {
        if (busy) return
        if (listening) { status.text = "Várd meg, amíg a beszédfelismerő lezárja az aktuális szakaszt."; return }
        val said = parts.joinToString(" ").trim()
        if (said.isEmpty()) { status.text = "Előbb beszélj angolul."; return }
        if (access.text.toString().trim().isEmpty()) { status.text = "Add meg a Netlify hozzáférési kódot."; return }
        generation++
        cancelTimer()
        parts.clear()
        updatePending()
        transcript.append("\nTe: $said\n")
        askAI(said)
    }
    private fun askAI(said: String) {
        busy = true
        status.text = "Az AI ellenőrzi a mondatot..."
        val code = access.text.toString().trim()
        val selectedTopic = listOf("everyday life", "travel", "work and finance")[topic.selectedItemPosition]
        val messages = JSONArray()
        val instructions = "You are an adaptive English speaking tutor for a Hungarian learner. Topic: $selectedTopic. Tentative difficulty ${levels[level - 1]}, never a ceiling. Learning notes: ${notes.take(180)}. For EVERY learner turn, explicitly check grammar, vocabulary, and natural phrasing. If there is a clear error, give ONE concise correction and a brief reason in Hungarian, then continue a natural English conversation. If correct, do not invent errors. Do not judge pronunciation from transcription or confuse recognition errors with learner errors. Return ONLY JSON with fields reply (natural short English response), correction (empty string if no clear error, otherwise concise correct English sentence), explanation_hu (short Hungarian explanation or empty), adjustment (integer -1, 0, 1 only with strong multi-turn evidence), notes (max 180 chars). Avoid markdown."
        messages.put(JSONObject().put("role", "system").put("content", instructions))
        history.forEach { messages.put(JSONObject().put("role", it.first).put("content", it.second)) }
        messages.put(JSONObject().put("role", "user").put("content", said))
        thread {
            var conn: HttpURLConnection? = null
            try {
                conn = (URL(endpoint).openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"; doOutput = true; connectTimeout = 15000; readTimeout = 45000
                    setRequestProperty("Content-Type", "application/json")
                }
                val payload = JSONObject().put("accessCode", code).put("model", "gpt-4o-mini").put("messages", messages)
                conn.outputStream.use { it.write(payload.toString().toByteArray(Charsets.UTF_8)) }
                val http = conn.responseCode
                val body = (if (http in 200..299) conn.inputStream else conn.errorStream).bufferedReader().use { it.readText() }
                if (body.trimStart().startsWith("<")) throw Exception("Netlify HTML-válasz (HTTP $http)")
                val response = JSONObject(body)
                if (http !in 200..299) throw Exception(response.optString("error", "HTTP $http"))
                val answer = JSONObject(response.getString("content"))
                val reply = answer.optString("reply", "Could you repeat that?")
                val correction = answer.optString("correction", "").trim()
                val explanation = answer.optString("explanation_hu", "").trim()
                val adjustment = answer.optInt("adjustment", 0).coerceIn(-1, 1)
                val newNotes = answer.optString("notes", "").take(180)
                val tokens = response.optJSONObject("usage")?.optLong("total_tokens", 0L) ?: 0L
                runOnUiThread {
                    turns++
                    if (turns % 4 == 0) level = (level + adjustment).coerceIn(1, 6)
                    if (newNotes.isNotBlank()) notes = newNotes
                    prefs.edit().putInt("turns", turns).putInt("difficulty", level).putString("notes", notes).apply()
                    val month = java.text.SimpleDateFormat("yyyy-MM", Locale.US).format(java.util.Date())
                    prefs.edit().putLong("tokens_$month", prefs.getLong("tokens_$month", 0L) + tokens).apply()
                    history.addLast("user" to said)
                    history.addLast("assistant" to reply)
                    while (history.size > 6) history.removeFirst()
                    if (correction.isNotEmpty()) transcript.append("Javítás: $correction\n${explanation}\n")
                    else transcript.append("Javítás: nincs egyértelmű hiba.\n")
                    transcript.append("AI: $reply\n")
                    updateStats()
                    busy = false
                    status.text = "Válasz elkészült."
                    val spoken = if (correction.isNotEmpty()) "A better way to say it is: $correction. $reply" else reply
                    speak(spoken)
                }
            } catch (e: Exception) { runOnUiThread { busy = false; status.text = "API-hiba: ${e.message}" } }
            finally { conn?.disconnect() }
        }
    }
    override fun onDestroy() {
        generation++
        cancelTimer()
        recognizer?.cancel()
        recognizer?.destroy()
        tts?.stop()
        tts?.shutdown()
        super.onDestroy()
    }
}
