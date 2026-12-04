package id.alarmadzan.app

import android.app.AlarmManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.os.Build
import org.json.JSONObject

object AlarmScheduler {
    private const val PREFS = "alarm_adzan_prefs"
    private const val KEY_JSON = "schedule_json"
    private const val KEY_COUNT = "scheduled_count"
    private const val MAX_SLOTS = 64

    fun saveAndSchedule(context: Context, jsonPayload: String) {
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        prefs.edit().putString(KEY_JSON, jsonPayload).apply()
        scheduleFromJson(context, jsonPayload)
    }

    fun rescheduleFromPrefs(context: Context) {
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val raw = prefs.getString(KEY_JSON, null) ?: return
        scheduleFromJson(context, raw)
    }

    private fun scheduleFromJson(context: Context, jsonPayload: String) {
        val am = context.getSystemService(Context.ALARM_SERVICE) as AlarmManager
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val prevCount = prefs.getInt(KEY_COUNT, MAX_SLOTS).coerceIn(0, MAX_SLOTS)

        // Batalkan alarm lama agar tidak bertumpuk saat kota/jadwal/acara berubah
        for (reqCode in 0 until prevCount) {
            val cancelIntent = Intent(context, AlarmReceiver::class.java)
            val pi = PendingIntent.getBroadcast(
                context,
                reqCode,
                cancelIntent,
                PendingIntent.FLAG_NO_CREATE or PendingIntent.FLAG_IMMUTABLE
            )
            if (pi != null) {
                am.cancel(pi)
                pi.cancel()
            }
        }

        val root = try {
            JSONObject(jsonPayload)
        } catch (_: Exception) {
            return
        }
        val events = root.optJSONArray("events") ?: return
        val nowMs = System.currentTimeMillis()

        val canExact = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            am.canScheduleExactAlarms()
        } else {
            true
        }

        val showAppIntent = PendingIntent.getActivity(
            context,
            999,
            Intent(context, MainActivity::class.java).apply {
                flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
            },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )

        var scheduled = 0
        for (i in 0 until events.length()) {
            if (scheduled >= MAX_SLOTS) break
            val ev = events.optJSONObject(i) ?: continue
            val triggerAtMs = ev.optLong("triggerAtMs", 0L)
            if (triggerAtMs <= nowMs + 1000L) continue

            val actionType = ev.optString("action", ev.optString("type", "start_alarm"))
            val prayerName = ev.optString("prayerName", "Adzan")
            val cityName = ev.optString("cityName", "Indonesia")
            val hhmm = ev.optString("hhmm", "")
            val volPct = ev.optInt("volumePct", 85).coerceIn(5, 100)

            val title = when (actionType) {
                "start_tarhim" -> "Tarhim Pra-$prayerName"
                "stop_tarhim" -> "Waktu $prayerName"
                else -> "Waktu $prayerName ($hhmm)"
            }
            val subtitle = when (actionType) {
                "start_tarhim" -> "$cityName • Otomatis berhenti jam $hhmm"
                else -> "$cityName • Jadwal Kemenag RI"
            }

            val intent = Intent(context, AlarmReceiver::class.java).apply {
                putExtra(AlarmReceiver.EXTRA_ACTION, actionType)
                putExtra(AlarmReceiver.EXTRA_ASSET, ev.optString("assetFile", ""))
                putExtra(AlarmReceiver.EXTRA_TITLE, title)
                putExtra(AlarmReceiver.EXTRA_SUBTITLE, subtitle)
                putExtra(AlarmReceiver.EXTRA_VOLUME, volPct / 100.0f)
            }
            val pi = PendingIntent.getBroadcast(
                context,
                scheduled,
                intent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )

            try {
                if (canExact) {
                    val info = AlarmManager.AlarmClockInfo(triggerAtMs, showAppIntent)
                    am.setAlarmClock(info, pi)
                } else {
                    am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, triggerAtMs, pi)
                }
                scheduled++
            } catch (_: SecurityException) {
                am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, triggerAtMs, pi)
                scheduled++
            }
        }
        prefs.edit().putInt(KEY_COUNT, scheduled).apply()
    }
}
