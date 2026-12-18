package com.spellstack.tapoviewer

import android.os.Bundle
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import androidx.appcompat.app.AppCompatActivity
import com.google.android.exoplayer2.ExoPlayer
import com.google.android.exoplayer2.MediaItem
import com.google.android.exoplayer2.ui.PlayerView

class MainActivity : AppCompatActivity() {
    private var player: ExoPlayer? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(16, 16, 16, 16)
        }

        val ip = EditText(this).apply { hint = "Camera IP (e.g. 192.168.1.50)" }
        val user = EditText(this).apply { hint = "Camera Account username" }
        val pass = EditText(this).apply { hint = "Camera Account password" }
        val connect = Button(this).apply { text = "Connect" }

        val playerView = PlayerView(this).apply {
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                0, 1f
            )
        }

        connect.setOnClickListener {
            val rtsp = "rtsp://${user.text}:${pass.text}@${ip.text}:554/stream2"
            startStream(rtsp, playerView)
        }

        layout.addView(ip)
        layout.addView(user)
        layout.addView(pass)
        layout.addView(connect)
        layout.addView(playerView)
        setContentView(layout)
    }

    private fun startStream(url: String, playerView: PlayerView) {
        player?.release()
        player = ExoPlayer.Builder(this).build().also { exo ->
            playerView.player = exo
            exo.setMediaItem(MediaItem.fromUri(url))
            exo.prepare()
            exo.playWhenReady = true
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        player?.release()
    }
}
