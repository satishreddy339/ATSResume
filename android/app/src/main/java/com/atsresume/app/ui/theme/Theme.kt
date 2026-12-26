package com.atsresume.app.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

val IndigoPrimary = Color(0xFF4F46E5)
val SlateDark = Color(0xFF0F172A)
val SlateBg = Color(0xFFF8FAFC)
val EmeraldOk = Color(0xFF059669)
val AmberWarn = Color(0xFFD97706)
val RoseBad = Color(0xFFE11D48)

private val LightColors = lightColorScheme(
    primary = IndigoPrimary,
    onPrimary = Color.White,
    secondary = SlateDark,
    background = SlateBg,
    surface = Color.White,
    onSurface = Color(0xFF0F172A)
)

@Composable
fun ATSResumeTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = LightColors,
        content = content
    )
}
