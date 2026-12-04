package id.alarmadzan.app

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import androidx.core.content.ContextCompat

class AlarmReceiver : BroadcastReceiver() {

    companion object {
        const val EXTRA_ACTION = "event_action"
        const val EXTRA_ASSET = "asset_file"
        const val EXTRA_TITLE = "title"
        const val EXTRA_SUBTITLE = "subtitle"
        const val EXTRA_VOLUME = "volume"
    }

    override fun onReceive(context: Context, intent: Intent) {
        val actionType = intent.getStringExtra(EXTRA_ACTION) ?: return
        if (actionType == "stop_tarhim") {
            val stopIntent = Intent(context, AlarmPlaybackService::class.java).apply {
                action = AlarmPlaybackService.ACTION_STOP
            }
            context.startService(stopIntent)
            return
        }

        val asset = intent.getStringExtra(EXTRA_ASSET).orEmpty()
        if (asset.isBlank()) return

        val playIntent = Intent(context, AlarmPlaybackService::class.java).apply {
            action = AlarmPlaybackService.ACTION_PLAY
            putExtra(AlarmPlaybackService.EXTRA_ASSET, asset)
            putExtra(AlarmPlaybackService.EXTRA_TITLE, intent.getStringExtra(EXTRA_TITLE).orEmpty())
            putExtra(AlarmPlaybackService.EXTRA_SUBTITLE, intent.getStringExtra(EXTRA_SUBTITLE).orEmpty())
            putExtra(AlarmPlaybackService.EXTRA_VOLUME, intent.getFloatExtra(EXTRA_VOLUME, 0.85f))
            putExtra(AlarmPlaybackService.EXTRA_START_MS, 0)
        }
        ContextCompat.startForegroundService(context, playIntent)
    }
}
