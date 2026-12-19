package com.spellstack.tapoviewer

import android.content.Context
import android.net.Uri
import android.net.wifi.WifiManager
import android.os.Bundle
import android.text.format.Formatter
import android.widget.*
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import com.google.android.exoplayer2.ExoPlayer
import com.google.android.exoplayer2.MediaItem
import com.google.android.exoplayer2.PlaybackException
import com.google.android.exoplayer2.Player
import com.google.android.exoplayer2.ui.PlayerView
import kotlinx.coroutines.*
import org.json.JSONArray
import org.json.JSONObject
import java.net.InetSocketAddress
import java.net.Socket

class MainActivity : AppCompatActivity() {

    private var player: ExoPlayer? = null
    private lateinit var playerView: PlayerView
    private lateinit var etIp: EditText
    private lateinit var etUser: EditText
    private lateinit var etPass: EditText
    private lateinit var spStreamPreset: Spinner
    private lateinit var tvStatus: TextView
    private lateinit var tvBadge: TextView
    private lateinit var btnConnect: Button
    private lateinit var btnSaveCam: Button
    private lateinit var btnScanLan: Button
    private lateinit var llSavedCameras: LinearLayout

    private val mainScope = CoroutineScope(Dispatchers.Main + Job())

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        // Catch runtime errors gracefully
        Thread.setDefaultUncaughtExceptionHandler { _, throwable ->
            runOnUiThread {
                try {
                    AlertDialog.Builder(this)
                        .setTitle("Application Error")
                        .setMessage("An unexpected error occurred: ${throwable.localizedMessage}")
                        .setPositiveButton("OK", null)
                        .show()
                } catch (_: Exception) {}
            }
        }

        initViews()
        setupPresets()
        loadSavedProfiles()

        btnConnect.setOnClickListener { connectStream() }
        btnSaveCam.setOnClickListener { saveCurrentProfile() }
        btnScanLan.setOnClickListener { scanLanForCameras() }
    }

    private fun initViews() {
        playerView = findViewById(R.id.playerView)
        etIp = findViewById(R.id.etIp)
        etUser = findViewById(R.id.etUser)
        etPass = findViewById(R.id.etPass)
        spStreamPreset = findViewById(R.id.spStreamPreset)
        tvStatus = findViewById(R.id.tvStatus)
        tvBadge = findViewById(R.id.tvBadge)
        btnConnect = findViewById(R.id.btnConnect)
        btnSaveCam = findViewById(R.id.btnSaveCam)
        btnScanLan = findViewById(R.id.btnScanLan)
        llSavedCameras = findViewById(R.id.llSavedCameras)

        val prefs = getSharedPreferences("tapo_prefs", Context.MODE_PRIVATE)
        etIp.setText(prefs.getString("ip", ""))
        etUser.setText(prefs.getString("user", ""))
        etPass.setText(prefs.getString("pass", ""))
    }

    private fun setupPresets() {
        val presets = arrayOf(
            "Stream 2 (SD Substream - Low Latency)",
            "Stream 1 (HD Main Stream)",
            "Stream 6 (Dual-Lens Substream)",
            "Stream 7 (Dual-Lens HD)"
        )
        val adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item, presets)
        spStreamPreset.adapter = adapter
    }

    private fun getSelectedStreamPath(): String {
        return when (spStreamPreset.selectedItemPosition) {
            1 -> "stream1"
            2 -> "stream6"
            3 -> "stream7"
            else -> "stream2"
        }
    }

    private fun connectStream() {
        val ipRaw = etIp.text.toString().trim()
        val userRaw = etUser.text.toString().trim()
        val passRaw = etPass.text.toString().trim()

        if (ipRaw.isEmpty()) {
            Toast.makeText(this, "Please enter a Camera IP address", Toast.LENGTH_SHORT).show()
            return
        }

        getSharedPreferences("tapo_prefs", Context.MODE_PRIVATE).edit()
            .putString("ip", ipRaw)
            .putString("user", userRaw)
            .putString("pass", passRaw)
            .apply()

        val cleanIp = ipRaw.removePrefix("rtsp://").removeSuffix("/")
        val formattedIp = if (!cleanIp.contains(":")) "$cleanIp:554" else cleanIp
        val streamPath = getSelectedStreamPath()

        val rtspUrl = if (userRaw.isNotEmpty() || passRaw.isNotEmpty()) {
            val encUser = Uri.encode(userRaw)
            val encPass = Uri.encode(passRaw)
            val auth = if (encPass.isNotEmpty()) "$encUser:$encPass" else encUser
            "rtsp://$auth@$formattedIp/$streamPath"
        } else {
            "rtsp://$formattedIp/$streamPath"
        }

        tvStatus.text = "🟡 Connecting..."
        tvStatus.setTextColor(ContextCompat.getColor(this, R.color.accent))
        tvBadge.text = getSelectedStreamPath().uppercase()

        startStream(rtspUrl)
    }

    private fun startStream(url: String) {
        try {
            player?.release()
            player = ExoPlayer.Builder(this).build().also { exo ->
                playerView.player = exo
                exo.addListener(object : Player.Listener {
                    override fun onPlaybackStateChanged(playbackState: Int) {
                        if (playbackState == Player.STATE_READY) {
                            tvStatus.text = "🟢 LIVE (${getSelectedStreamPath().uppercase()})"
                            tvStatus.setTextColor(ContextCompat.getColor(this@MainActivity, R.color.live_green))
                        }
                    }

                    override fun onPlayerError(error: PlaybackException) {
                        tvStatus.text = "🔴 Stream Offline"
                        tvStatus.setTextColor(ContextCompat.getColor(this@MainActivity, android.R.color.holo_red_light))
                        Toast.makeText(
                            this@MainActivity,
                            "Error: ${error.localizedMessage ?: "Connection failed"}",
                            Toast.LENGTH_LONG
                        ).show()
                    }
                })

                val mediaItem = MediaItem.fromUri(Uri.parse(url))
                exo.setMediaItem(mediaItem)
                exo.prepare()
                exo.playWhenReady = true
            }
        } catch (e: Exception) {
            Toast.makeText(this, "Failed: ${e.localizedMessage}", Toast.LENGTH_LONG).show()
        }
    }

    private fun saveCurrentProfile() {
        val ip = etIp.text.toString().trim()
        val user = etUser.text.toString().trim()
        val pass = etPass.text.toString().trim()
        if (ip.isEmpty()) {
            Toast.makeText(this, "Enter IP to save profile", Toast.LENGTH_SHORT).show()
            return
        }

        val prefs = getSharedPreferences("tapo_profiles", Context.MODE_PRIVATE)
        val jsonStr = prefs.getString("profiles", "[]") ?: "[]"
        val array = JSONArray(jsonStr)

        val obj = JSONObject().apply {
            put("name", "Camera ($ip)")
            put("ip", ip)
            put("user", user)
            put("pass", pass)
            put("preset", spStreamPreset.selectedItemPosition)
        }
        array.put(obj)

        prefs.edit().putString("profiles", array.toString()).apply()
        Toast.makeText(this, "Profile Saved!", Toast.LENGTH_SHORT).show()
        loadSavedProfiles()
    }

    private fun loadSavedProfiles() {
        llSavedCameras.removeAllViews()
        val prefs = getSharedPreferences("tapo_profiles", Context.MODE_PRIVATE)
        val jsonStr = prefs.getString("profiles", "[]") ?: "[]"
        val array = JSONArray(jsonStr)

        if (array.length() == 0) {
            val tvEmpty = TextView(this).apply {
                text = "No saved camera profiles"
                setTextColor(ContextCompat.getColor(this@MainActivity, R.color.text_muted))
                textSize = 12f
            }
            llSavedCameras.addView(tvEmpty)
            return
        }

        for (i in 0 until array.length()) {
            val obj = array.getJSONObject(i)
            val ip = obj.optString("ip")
            val user = obj.optString("user")
            val pass = obj.optString("pass")
            val preset = obj.optInt("preset", 0)

            val btn = Button(this).apply {
                text = "📹 $ip"
                textSize = 12f
                setTextColor(ContextCompat.getColor(this@MainActivity, R.color.accent))
                background = ContextCompat.getDrawable(this@MainActivity, R.drawable.bg_btn_outline)
                setPadding(24, 0, 24, 0)
                setOnClickListener {
                    etIp.setText(ip)
                    etUser.setText(user)
                    etPass.setText(pass)
                    spStreamPreset.setSelection(preset)
                    connectStream()
                }
            }

            val params = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply { marginEnd = 16 }

            llSavedCameras.addView(btn, params)
        }
    }

    private fun scanLanForCameras() {
        btnScanLan.text = "Scanning..."
        btnScanLan.isEnabled = false

        val foundIps = mutableListOf<String>()

        mainScope.launch {
            withContext(Dispatchers.IO) {
                try {
                    val wifiManager = applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager
                    @Suppress("DEPRECATION")
                    val ipAddress = Formatter.formatIpAddress(wifiManager.connectionInfo.ipAddress)
                    val subnet = ipAddress.substringBeforeLast(".")

                    val jobs = mutableListOf<Job>()
                    for (i in 1..254) {
                        val host = "$subnet.$i"
                        jobs += launch {
                            try {
                                val socket = Socket()
                                socket.connect(InetSocketAddress(host, 554), 250) // RTSP port
                                socket.close()
                                synchronized(foundIps) { foundIps.add(host) }
                            } catch (_: Exception) {}
                        }
                    }
                    jobs.joinAll()
                } catch (_: Exception) {}
            }

            btnScanLan.text = "🔍 Scan LAN"
            btnScanLan.isEnabled = true

            if (foundIps.isEmpty()) {
                Toast.makeText(this@MainActivity, "No RTSP devices found on LAN", Toast.LENGTH_SHORT).show()
            } else {
                AlertDialog.Builder(this@MainActivity)
                    .setTitle("Discovered Cameras (${foundIps.size})")
                    .setItems(foundIps.toTypedArray()) { _, which ->
                        etIp.setText(foundIps[which])
                    }
                    .setNegativeButton("Cancel", null)
                    .show()
            }
        }
    }

    override fun onStop() {
        super.onStop()
        player?.pause()
    }

    override fun onDestroy() {
        super.onDestroy()
        mainScope.cancel()
        try {
            player?.release()
            player = null
        } catch (_: Exception) {}
    }
}
