package com.example.myapplication.presentation

import android.content.Context
import java.util.Properties

/**
 * Settings for sending data live to the broker.
 *
 * The broker login is NOT written in the code. It is read from
 *     app/src/main/assets/broker.properties
 * a small file that stays on your computer: .gitignore keeps it off GitHub.
 * Copy broker.properties.example (same folder) to broker.properties and fill it in.
 *
 * Without that file the app still records everything and keeps it on the watch,
 * it just doesn't send live (the screen then says RECORDING instead of REC · LIVE).
 */
object LiveConfig {
    @Volatile var ENABLED = false              // true once broker.properties was read and filled in
        private set
    @Volatile var BROKER_URL = ""              // e.g. ssl://abc123.ala.us-east-1.emqxsl.com:8883
        private set
    @Volatile var USERNAME = ""
        private set
    @Volatile var PASSWORD = ""
        private set

    const val DELETE_AFTER_CONFIRMED = true      // delete on the watch only after the laptop verified the checksum
    const val POLL_MS = 500L                     // check for new data twice per second
    const val RETRY_MS = 5_000L                  // wait 5 s between reconnect attempts
    const val MAX_BYTES_PER_MESSAGE = 64 * 1024  // up to 64 KB per message when catching up

    /** Reads assets/broker.properties. Safe to call many times. */
    @Synchronized
    fun load(ctx: Context) {
        try {
            val p = Properties()
            ctx.assets.open("broker.properties").use { p.load(it) }
            val url = normalize(p.getProperty("broker_url", ""))
            val user = p.getProperty("username", "").trim()
            val pass = p.getProperty("password", "").trim()
            val filledIn = url.isNotEmpty() && user.isNotEmpty() && pass.isNotEmpty() &&
                    !url.contains("YOUR-") && !user.contains("YOUR-") && !pass.contains("YOUR-")
            BROKER_URL = url; USERNAME = user; PASSWORD = pass
            ENABLED = filledIn
        } catch (e: Exception) {
            ENABLED = false                      // no broker.properties: record offline only
        }
    }

    /** "abc.emqxsl.com" -> "ssl://abc.emqxsl.com:8883" (adds what people often forget). */
    private fun normalize(raw: String): String {
        var url = raw.trim().removePrefix("https://").removePrefix("mqtts://").trimEnd('/')
        if (url.isEmpty()) return ""
        if (!url.contains("://")) url = "ssl://$url"
        if (!Regex(":\\d+$").containsMatchIn(url)) url += ":8883"
        return url
    }
}
