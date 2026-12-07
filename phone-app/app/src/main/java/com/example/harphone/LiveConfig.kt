package com.example.harphone

object LiveConfig {
    const val ENABLED = true

    // Your EMQX deployment address. "ssl://" = encrypted, 8883 = MQTT over TLS.
    const val BROKER_URL = "ssl://c19b4345.ala.us-east-1.emqxsl.com:8883"
    const val USERNAME = "har-user"
    const val PASSWORD = "Leelavathi@6265"

    const val DELETE_AFTER_CONFIRMED = true      // delete on watch only after the laptop verified the checksum
    const val POLL_MS = 500L                     // check for new data twice per second
    const val RETRY_MS = 5_000L                  // wait 5 s between reconnect attempts
    const val MAX_BYTES_PER_MESSAGE = 64 * 1024  // up to 64 KB per message when catching up
}