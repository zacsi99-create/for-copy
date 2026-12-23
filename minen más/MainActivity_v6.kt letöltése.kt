package hu.schmiedt.englishpartner

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.os.Bundle
import android.speech.RecognizerIntent
import android.speech.tts.TextToSpeech
import android.speech.tts.Voice
import android.text.InputType
import android.view.ViewGroup
import android.widget.*
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale
import kotlin.concurrent.thread

class MainActivity : Activity(), TextToSpeech.OnInitListener {
    private lateinit var key: EditText
    private lateinit var status: TextView
    private lateinit var transcript: TextView
    private lateinit var budget: TextView
    private lateinit var topic: Spinner
    private lateinit var voiceSpinner: Spinner
    private lateinit var speedLabel: TextView
    private lateinit var pendingView: TextView
    private var tts: TextToSpeech? = null
    private var voices: List<Voice> = emptyList()
    private val history = ArrayDeque<Pair<String, String>>()
    private val prefs by lazy { getSharedPreferences("learning", MODE_PRIVATE) }
    private var busy = false
    private var turns = 0
    private var difficulty = 2
    private var learnerNotes = ""
    private val segments = mutableListOf<String>()
    private val requestSpeech = 20
    private val requestMic = 21
    private var speed = 0.9f

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        difficulty = prefs.getInt("difficulty", 2).coerceIn(1, 6)
        turns = prefs.getInt("turns", 0)
        learnerNotes = prefs.getString("notes", "") ?: ""
        speed = prefs.getFloat("tts_speed", 0.9f).coerceIn(0.7f, 1.2f)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(28, 20, 28, 20)
            setBackgroundColor(Color.rgb(239, 245, 251))
        }
        val scroll = ScrollView(this)
        val content = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        scroll.addView(content)
        root.addView(scroll, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        content.addView(TextView(this).apply { text = "English Partner AI v6"; textSize = 26f; setTextColor(Color.rgb(20,43,72)) })
        content.addView(TextView(this).apply { text = "Adaptív A1–C2 • Te döntöd el, mikor fejezed be" })
        key = EditText(this).apply {
            hint = "Privát Netlify hozzáférési kód"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
            isSingleLine = true
        }
        content.addView(key)
        topic = Spinner(this)
        topic.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item,
            listOf("Hétköznapi angol", "Utazás", "Munka és pénzügyek"))
        content.addView(topic)
        content.addView(Button(this).apply { text = "🎙 Beszélek / folytatom"; setOnClickListener { listen() } })
        pendingView = TextView(this).apply { text = "Még nincs rögzített mondat."; textSize = 17f }
        content.addView(pendingView)
        content.addView(Button(this).apply { text = "Befejeztem – küldés az AI-nak"; setOnClickListener { finishSpeaking() } })
        content.addView(Button(this).apply { text = "Elmondott szöveg törlése"; setOnClickListener { segments.clear(); updatePending() } })
        content.addView(TextView(this).apply { text = "Angol beszédhang"; textSize = 17f })
        voiceSpinner = Spinner(this)
        content.addView(voiceSpinner)
        voiceSpinner.onItemSelectedListener = object : android.widget.AdapterView.OnItemSelectedListener {
            override fun onNothingSelected(parent: android.widget.AdapterView<*>?) {}
            override fun onItemSelected(parent: android.widget.AdapterView<*>?, view: android.view.View?, position: Int, id: Long) {
                val voice = voices.getOrNull(position) ?: return
                tts?.voice = voice
                prefs.edit().putString("tts_voice", voice.name).apply()
            }
        }
        speedLabel = TextView(this)
        content.addView(speedLabel)
        val speedBar = SeekBar(this).apply {
            max = 50
            progress = ((speed - 0.7f) * 100).toInt().coerceIn(0, 50)
        }
        content.addView(speedBar)
        fun showSpeed() { speedLabel.text = "Beszédsebesség: %.2f×".format(Locale.US, speed) }
        showSpeed()
        speedBar.setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
            override fun onProgressChanged(bar: SeekBar?, progress: Int, fromUser: Boolean) {
                speed = 0.7f + progress / 100f
                tts?.setSpeechRate(speed)
                showSpeed()
                if (fromUser) prefs.edit().putFloat("tts_speed", speed).apply()
            }
            override fun onStartTrackingTouch(bar: SeekBar?) {}
            override fun onStopTrackingTouch(bar: SeekBar?) {}
        })
        content.addView(Button(this).apply {
            text = "Hangpróba"
            setOnClickListener { speak("Hello! Let's practice English together.") }
        })
        content.addView(Button(this).apply { text = "Hang leállítása"; setOnClickListener { tts?.stop() } })
        content.addView(Button(this).apply {
            text = "Beszélgetés törlése"
            setOnClickListener { history.clear(); segments.clear(); transcript.text = ""; updatePending(); status.text = "Beszélgetés törölve." }
        })
        status = TextView(this).apply { text = "Készen áll."; textSize = 16f }
        content.addView(status)
        budget = TextView(this).apply { textSize = 14f }
        content.addView(budget)
        transcript = TextView(this).apply { textSize = 17f; setTextColor(Color.rgb(22,37,57)) }
        content.addView(transcript)
        content.addView(TextView(this).apply {
            text = "A telefon beszédfelismerője szünetnél lezárhat egy szakaszt. A Folytatom gombbal új szakaszt adhatsz hozzá; az AI csak a Befejeztem gomb után válaszol."
            textSize = 12f
        })
        setContentView(root)
        showUsage()
        tts = TextToSpeech(this, this)
    }

    override fun onInit(code: Int) {
        if (code != TextToSpeech.SUCCESS) { status.text = "A szövegfelolvasó nem indult."; return }
        val engine = tts ?: return
        engine.language = Locale.US
        engine.setSpeechRate(speed)
        voices = (engine.voices ?: emptySet()).filter {
            it.locale.language == "en" && !it.isNetworkConnectionRequired
        }.sortedWith(compareBy({ it.locale.toLanguageTag() }, { it.name }))
        if (voices.isEmpty()) {
            voiceSpinner.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item, listOf("Alapértelmezett angol hang"))
            return
        }
        voiceSpinner.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item,
            voices.map { "${it.locale.toLanguageTag()} • ${it.name}" })
        val saved = prefs.getString("tts_voice", "")
        val selected = voices.indexOfFirst { it.name == saved }.let { if (it >= 0) it else 0 }
        voiceSpinner.setSelection(selected)
        engine.voice = voices[selected]
    }

    private fun speak(text: String) {
        val engine = tts ?: return
        engine.setSpeechRate(speed)
        engine.speak(text, TextToSpeech.QUEUE_FLUSH, null, "english_reply")
    }

    private fun updatePending() {
        pendingView.text = if (segments.isEmpty()) "Még nincs rögzített mondat."
            else "Eddig elmondtad:\n" + segments.joinToString(" ")
    }

    private fun listen() {
        if (busy) return
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), requestMic)
            return
        }
        tts?.stop()
        try {
            val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE, "en-US")
                putExtra(RecognizerIntent.EXTRA_PROMPT, "Beszélj, majd a folytatáshoz nyomd meg újra a gombot")
            }
            startActivityForResult(intent, requestSpeech)
        } catch (e: Exception) { status.text = "Beszédfelismerési hiba: ${e.message}" }
    }

    @Deprecated("Activity result API")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == requestSpeech) {
            if (resultCode == RESULT_OK) {
                val said = data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull()?.trim()
                if (!said.isNullOrEmpty()) { segments.add(said); updatePending(); status.text = "Folytathatod, vagy nyomd meg: Befejeztem." }
            } else status.text = "Nem érkezett új szöveg. Folytathatod."
        }
    }

    private fun finishSpeaking() {
        if (busy) return
        val said = segments.joinToString(" ").trim()
        if (said.isEmpty()) { status.text = "Előbb mondj valamit."; return }
        if (key.text.toString().trim().isEmpty()) { status.text = "Add meg a Netlify hozzáférési kódot."; return }
        segments.clear()
        updatePending()
        transcript.append("\nTe: $said\n")
        askAI(said)
    }

    private fun showUsage() {
        val month = java.text.SimpleDateFormat("yyyy-MM", Locale.US).format(java.util.Date())
        val used = prefs.getLong("tokens_$month", 0)
        val levels = listOf("A1", "A2", "B1", "B2", "C1", "C2")
        budget.text = "Gyakorlási nehézség: ${levels[difficulty - 1]} (becslés) • $turns válasz • Havi AI-tokenek: $used"
    }

    private fun askAI(said: String) {
        busy = true
        status.text = "Az AI válaszol..."
        val accessCode = key.text.toString().trim()
        val chosenTopic = listOf("everyday life", "travel", "work and finance")[topic.selectedItemPosition]
        val messages = JSONArray()
        val levels = listOf("A1", "A2", "B1", "B2", "C1", "C2")
        val instructions = "You are a warm adaptive English conversation partner for a Hungarian learner. Topic: $chosenTopic. Current tentative practice difficulty: ${levels[difficulty - 1]}; it is NOT a fixed ceiling. Previous learning notes: ${learnerNotes.take(240)}. Converse naturally, not as an interrogation. Give a short spoken reply, optionally one gentle correction, and vary between follow-up questions, comments and roleplay. If the learner says they do not understand, rephrase more simply and briefly explain in Hungarian if needed. If they are fluent, gradually increase complexity. Do not infer comprehension or pronunciation from speech transcription alone. Return ONLY a JSON object with fields: reply (string, natural spoken response without markdown), adjustment (integer -1, 0 or 1; change only with strong evidence over several turns), notes (short useful learner observations, max 180 characters, avoid personal details). Avoid treating one short answer as poor ability."
        messages.put(JSONObject().put("role", "system").put("content", instructions))
        history.forEach { messages.put(JSONObject().put("role", it.first).put("content", it.second)) }
        messages.put(JSONObject().put("role", "user").put("content", said))
        thread {
            var conn: HttpURLConnection? = null
            try {
                conn = (URL("https://glowing-arithmetic-e9e617-8hgf.netlify.app/.netlify/functions/chat").openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"; connectTimeout = 15000; readTimeout = 45000; doOutput = true
                    setRequestProperty("Content-Type", "application/json")
                }
                val payload = JSONObject().put("accessCode", accessCode).put("model", "gpt-4o-mini").put("messages", messages)
                conn.outputStream.use { it.write(payload.toString().toByteArray(Charsets.UTF_8)) }
                val httpStatus = conn.responseCode
                val response = (if (httpStatus in 200..299) conn.inputStream else conn.errorStream).bufferedReader().use { it.readText() }
                if (response.trimStart().startsWith("<")) throw Exception("A Netlify HTML-oldalt adott vissza (HTTP $httpStatus).")
                if (httpStatus !in 200..299) throw Exception(JSONObject(response).optString("error", "HTTP $httpStatus"))
                val json = JSONObject(response)
                val assessment = JSONObject(json.getString("content"))
                val answer = assessment.getString("reply")
                val adjustment = assessment.optInt("adjustment", 0).coerceIn(-1, 1)
                val notes = assessment.optString("notes", "").take(180)
                val tokens = json.optJSONObject("usage")?.optLong("total_tokens", 0) ?: 0L
                runOnUiThread {
                    turns += 1
                    if (turns % 4 == 0) difficulty = (difficulty + adjustment).coerceIn(1, 6)
                    if (notes.isNotBlank()) learnerNotes = notes
                    prefs.edit().putInt("difficulty", difficulty).putInt("turns", turns).putString("notes", learnerNotes).apply()
                    history.addLast("user" to said); history.addLast("assistant" to answer)
                    while (history.size > 6) history.removeFirst()
                    transcript.append("AI: $answer\n")
                    val month = java.text.SimpleDateFormat("yyyy-MM", Locale.US).format(java.util.Date())
                    prefs.edit().putLong("tokens_$month", prefs.getLong("tokens_$month", 0) + tokens).apply()
                    showUsage()
                    busy = false
                    status.text = "Hallgasd meg, majd beszélhetsz tovább."
                    speak(answer)
                }
            } catch (e: Exception) { runOnUiThread { busy = false; status.text = "API-hiba: ${e.message}" } }
            finally { conn?.disconnect() }
        }
    }
    override fun onDestroy() { tts?.stop(); tts?.shutdown(); super.onDestroy() }
}
