package com.spellstack.tapoviewer

import android.content.Context
import android.net.Uri
import android.os.Bundle
import android.text.InputType
import android.text.method.PasswordTransformationMethod
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import com.google.android.exoplayer2.ExoPlayer
import com.google.android.exoplayer2.MediaItem
import com.google.android.exoplayer2.PlaybackException
import com.google.android.exoplayer2.Player
import com.google.android.exoplayer2.ui.PlayerView

class MainActivity : AppCompatActivity() {
    private var player: ExoPlayer? = null
    private lateinit var ipInput: EditText
    private lateinit var userInput: EditText
    private lateinit var passInput: EditText

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        Thread.setDefaultUncaughtExceptionHandler { _, throwable ->
            runOnUiThread {
                try {
                    AlertDialog.Builder(this)
                        .setTitle("App Error")
                        .setMessage("An error occurred: ${throwable.localizedMessage}\n\nStack trace:\n${throwable.stackTraceToString().take(300)}")
                        .setPositiveButton("OK", null)
                        .show()
                } catch (_: Exception) {
                    Toast.makeText(this, "Error: ${throwable.localizedMessage}", Toast.LENGTH_LONG).show()
                }
            }
        }

        try {
            val prefs = getSharedPreferences("tapo_prefs", Context.MODE_PRIVATE)

            val layout = LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(24, 24, 24, 24)
            }

            ipInput = EditText(this).apply {
                hint = "Camera IP (e.g. 192.168.1.50)"
                setText(prefs.getString("ip", ""))
            }
            userInput = EditText(this).apply {
                hint = "Camera Account username"
                setText(prefs.getString("user", ""))
            }
            passInput = EditText(this).apply {
                hint = "Camera Account password"
                inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
                transformationMethod = PasswordTransformationMethod.getInstance()
                setText(prefs.getString("pass", ""))
            }
            val connect = Button(this).apply { text = "Connect" }

            val playerView = PlayerView(this).apply {
                layoutParams = LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    0, 1f
                )
            }

            connect.setOnClickListener {
                val ipRaw = ipInput.text.toString().trim()
                val userRaw = userInput.text.toString().trim()
                val passRaw = passInput.text.toString().trim()

                if (ipRaw.isEmpty()) {
                    Toast.makeText(this, "Please enter a Camera IP address", Toast.LENGTH_SHORT).show()
                    return@setOnClickListener
                }

                prefs.edit()
                    .putString("ip", ipRaw)
                    .putString("user", userRaw)
                    .putString("pass", passRaw)
                    .apply()

                val cleanIp = ipRaw.removePrefix("rtsp://").removeSuffix("/")
                val formattedIp = if (!cleanIp.contains(":")) "$cleanIp:554" else cleanIp

                val rtspUrl = if (userRaw.isNotEmpty() || passRaw.isNotEmpty()) {
                    val encUser = Uri.encode(userRaw)
                    val encPass = Uri.encode(passRaw)
                    val auth = if (encPass.isNotEmpty()) "$encUser:$encPass" else encUser
                    "rtsp://$auth@$formattedIp/stream2"
                } else {
                    "rtsp://$formattedIp/stream2"
                }

                startStream(rtspUrl, playerView)
            }

            layout.addView(ipInput)
            layout.addView(userInput)
            layout.addView(passInput)
            layout.addView(connect)
            layout.addView(playerView)
            setContentView(layout)
        } catch (e: Exception) {
            Toast.makeText(this, "Init Error: ${e.localizedMessage}", Toast.LENGTH_LONG).show()
        }
    }

    private fun startStream(url: String, playerView: PlayerView) {
        try {
            player?.release()
            player = ExoPlayer.Builder(this).build().also { exo ->
                playerView.player = exo
                exo.addListener(object : Player.Listener {
                    override fun onPlayerError(error: PlaybackException) {
                        Toast.makeText(
                            this@MainActivity,
                            "Stream error: ${error.localizedMessage ?: "Failed to connect"}",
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
            Toast.makeText(this, "Failed to start stream: ${e.localizedMessage}", Toast.LENGTH_LONG).show()
        }
    }

    override fun onStop() {
        super.onStop()
        player?.pause()
    }

    override fun onDestroy() {
        super.onDestroy()
        try {
            player?.release()
            player = null
        } catch (_: Exception) {}
    }
}
