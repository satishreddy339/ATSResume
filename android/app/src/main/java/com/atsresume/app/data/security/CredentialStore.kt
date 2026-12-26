package com.atsresume.app.data.security

import android.content.Context
import android.content.SharedPreferences
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey

/**
 * Android Keystore-backed encrypted credential store.
 * Protects the local/private backend URL, optional Bearer auth token, and optional
 * personal-use direct Gemini API key (never hardcoded in APK source).
 */
class CredentialStore(context: Context) {
    private val prefs: SharedPreferences

    init {
        val masterKey = MasterKey.Builder(context)
            .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
            .build()
        prefs = EncryptedSharedPreferences.create(
            context,
            "atsresume_secure_prefs",
            masterKey,
            EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
            EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
        )
    }

    var backendUrl: String
        get() = prefs.getString(KEY_BACKEND_URL, DEFAULT_BACKEND_URL) ?: DEFAULT_BACKEND_URL
        set(value) = prefs.edit().putString(KEY_BACKEND_URL, value.trim().trimEnd('/')).apply()

    var authToken: String
        get() = prefs.getString(KEY_AUTH_TOKEN, "") ?: ""
        set(value) = prefs.edit().putString(KEY_AUTH_TOKEN, value.trim()).apply()

    var personalGeminiKey: String
        get() = prefs.getString(KEY_DIRECT_GEMINI, "") ?: ""
        set(value) = prefs.edit().putString(KEY_DIRECT_GEMINI, value.trim()).apply()

    var defaultTemplate: String
        get() = prefs.getString(KEY_TEMPLATE, "minimal_ats") ?: "minimal_ats"
        set(value) = prefs.edit().putString(KEY_TEMPLATE, value).apply()

    fun maskedKey(value: String): String {
        if (value.isBlank()) return ""
        return if (value.length <= 8) "****" else "${value.take(4)}...${value.takeLast(4)}"
    }

    fun clearSecrets() {
        prefs.edit()
            .remove(KEY_AUTH_TOKEN)
            .remove(KEY_DIRECT_GEMINI)
            .apply()
    }

    companion object {
        // 10.0.2.2 routes from the Android Emulator directly to host machine localhost:8000
        const val DEFAULT_BACKEND_URL = "http://10.0.2.2:8000"
        private const val KEY_BACKEND_URL = "backend_url"
        private const val KEY_AUTH_TOKEN = "auth_token"
        private const val KEY_DIRECT_GEMINI = "personal_gemini_key"
        private const val KEY_TEMPLATE = "default_template"
    }
}
