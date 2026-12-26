package com.atsresume.app.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.atsresume.app.data.local.CachedResumeEntity
import com.atsresume.app.ui.MainUiState
import com.atsresume.app.ui.theme.AmberWarn
import com.atsresume.app.ui.theme.EmeraldOk
import com.atsresume.app.ui.theme.IndigoPrimary
import com.atsresume.app.ui.theme.RoseBad

@Composable
fun AiProviderConfigScreen(
    state: MainUiState,
    onSave: (String, String, String, Boolean) -> Unit,
    onTest: () -> Unit
) {
    var provider by remember { mutableStateOf(state.aiStatus?.provider ?: "gemini") }
    var model by remember { mutableStateOf(state.aiStatus?.model ?: "gemini-3.8-flash") }
    var apiKey by remember { mutableStateOf("") }

    LazyColumn(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item {
            Text("AI Provider Configuration", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
            Text("Gemini-first (via backend proxy). Keys are never embedded in the APK.", fontSize = 12.sp, color = Color.Gray)
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                listOf("gemini", "openai", "anthropic", "groq", "ollama").forEach { p ->
                    FilterChip(selected = provider == p, onClick = {
                        provider = p
                        model = when (p) {
                            "gemini" -> "gemini-3.8-flash"
                            "openai" -> "gpt-4.1"
                            "anthropic" -> "claude-sonnet-4-5"
                            "groq" -> "llama-3.3-70b-versatile"
                            else -> "llama3.1"
                        }
                    }, label = { Text(p, fontSize = 11.sp) })
                }
            }
        }
        item {
            OutlinedTextField(model, { model = it }, label = { Text("Model ID") }, modifier = Modifier.fillMaxWidth())
        }
        item {
            OutlinedTextField(
                value = apiKey,
                onValueChange = { apiKey = it },
                label = { Text("API Key (sent to local backend memory only)") },
                visualTransformation = PasswordVisualTransformation(),
                modifier = Modifier.fillMaxWidth()
            )
            if (state.aiStatus?.hasApiKey == true) {
                Text("Configured on backend: ${state.aiStatus.maskedKey}", fontSize = 11.sp, color = EmeraldOk)
            }
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { onSave(provider, model, apiKey, false); apiKey = "" }) { Text("Save") }
                OutlinedButton(onClick = onTest) { Text("Test Connection") }
                if (state.aiStatus?.hasApiKey == true) {
                    TextButton(onClick = { onSave(provider, model, "", true) }) { Text("Remove Key", color = RoseBad) }
                }
            }
        }
    }
}

@Composable
fun ReconstructionScreen(state: MainUiState, onReconstruct: (Boolean) -> Unit) {
    LazyColumn(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item {
            Text("Resume Reconstruction", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
            Text("Creates a new tailored version. Your master resume is never overwritten.", fontSize = 12.sp, color = Color.Gray)
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = { onReconstruct(false) }, enabled = !state.loading && state.activeResume != null) {
                    Text("Offline Cleanup")
                }
                Button(onClick = { onReconstruct(true) }, enabled = !state.loading && state.activeResume != null) {
                    Text("Reconstruct (AI)")
                }
            }
        }
        state.reconstruction?.let { r ->
            item {
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(14.dp)) {
                        Text("Provider: ${r.providerUsed} (${r.modelUsed})", fontWeight = FontWeight.Bold)
                        Text("Proposals generated: ${r.proposals.size}", fontSize = 13.sp)
                        Text("Integrity warnings: ${r.integrityWarnings.size}", fontSize = 13.sp, color = if (r.integrityWarnings.isEmpty()) EmeraldOk else RoseBad)
                    }
                }
            }
            items(r.missingInfoQuestions) { q ->
                Card(Modifier.fillMaxWidth()) {
                    Text("Clarification: $q", fontSize = 12.sp, color = AmberWarn, modifier = Modifier.padding(12.dp))
                }
            }
        }
    }
}

@Composable
fun BeforeAfterScreen(state: MainUiState, onAction: (String, String) -> Unit) {
    val props = state.proposals
    if (props.isEmpty()) {
        EmptyState("Run Reconstruction first to review Before vs After diffs.")
        return
    }
    LazyColumn(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item { Text("Before vs After Comparison", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold) }
        items(props) { p ->
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text("${p.section.uppercase()} · ${p.approvalStatus.uppercase()}", fontWeight = FontWeight.Bold, fontSize = 11.sp, color = IndigoPrimary)
                    Text("Original: ${p.originalText}", fontSize = 12.sp, color = RoseBad)
                    Text("Improved: ${p.proposedText}", fontSize = 12.sp, color = EmeraldOk)
                    Text("Reason: ${p.reason}", fontSize = 11.sp, color = Color.Gray)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Button(onClick = { onAction(p.id, "approved") }) { Text("Approve") }
                        OutlinedButton(onClick = { onAction(p.id, "rejected") }) { Text("Reject") }
                    }
                }
            }
        }
    }
}

@Composable
fun ResumePreviewScreen(state: MainUiState) {
    val text = state.activeResume?.plainTextPreview.orEmpty()
    if (text.isBlank()) {
        EmptyState("No resume loaded to preview.")
        return
    }
    LazyColumn(Modifier.fillMaxSize().padding(16.dp)) {
        item {
            Text("Resume Plain-Text Preview", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(8.dp))
            Card(Modifier.fillMaxWidth()) {
                Text(text, fontFamily = FontFamily.Monospace, fontSize = 11.sp, modifier = Modifier.padding(14.dp))
            }
        }
    }
}

@Composable
fun ExportResumeScreen(
    state: MainUiState,
    onGenerate: (String, String) -> Unit,
    onShareFormat: (String) -> Unit
) {
    var template by remember { mutableStateOf(state.defaultTemplate) }
    var style by remember { mutableStateOf("chronological") }

    LazyColumn(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item { Text("Export & Validate Resume", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold) }
        item {
            Text("Template", fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                listOf("minimal_ats", "professional_corporate", "senior_technical").forEach { t ->
                    FilterChip(selected = template == t, onClick = { template = t }, label = { Text(t.replace("_", " "), fontSize = 11.sp) })
                }
            }
        }
        item {
            Text("Format Style", fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                listOf("chronological", "combination", "functional").forEach { s ->
                    FilterChip(selected = style == s, onClick = { style = s }, label = { Text(s, fontSize = 11.sp) })
                }
            }
        }
        item {
            Button(
                onClick = { onGenerate(template, style) },
                enabled = !state.loading && state.activeResume != null,
                modifier = Modifier.fillMaxWidth()
            ) { Text("Generate & Validate DOCX / PDF / TXT") }
        }
        state.validation?.let { v ->
            item {
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text(
                            if (v.overallValidated) "VALIDATED — Ready to Share" else "Warnings — Review Report",
                            fontWeight = FontWeight.Bold,
                            color = if (v.overallValidated) EmeraldOk else AmberWarn
                        )
                        Text("Parsing: ${v.parsingStatus} · Formatting: ${v.formattingStatus} · PDF Text: ${v.pdfTextExtractable}", fontSize = 12.sp)
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Button(onClick = { onShareFormat("docx") }) { Text("DOCX") }
                            OutlinedButton(onClick = { onShareFormat("pdf") }) { Text("PDF") }
                            OutlinedButton(onClick = { onShareFormat("txt") }) { Text("TXT") }
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun VersionHistoryScreen(history: List<CachedResumeEntity>) {
    LazyColumn(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item { Text("Resume Version History (Room Cache)", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold) }
        if (history.isEmpty()) {
            item { EmptyState("No saved versions yet.") }
        } else {
            items(history) { h ->
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(14.dp)) {
                        Text(h.label, fontWeight = FontWeight.Bold)
                        Text(
                            "${if (h.isMaster) "Master" else "Tailored"} · Score: ${h.lastScore?.toInt() ?: "—"}",
                            fontSize = 12.sp,
                            color = Color.Gray
                        )
                    }
                }
            }
        }
    }
}

@Composable
fun SettingsScreen(
    state: MainUiState,
    onSave: (String, String, String, String) -> Unit
) {
    var url by remember { mutableStateOf(state.backendUrl) }
    var token by remember { mutableStateOf("") }
    var personalKey by remember { mutableStateOf("") }
    var template by remember { mutableStateOf(state.defaultTemplate) }

    LazyColumn(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item {
            Text("Settings (Android Keystore)", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
            Text("Recommended: connect to your local/private backend proxy. Use 10.0.2.2:8000 for Android emulator.", fontSize = 12.sp, color = Color.Gray)
        }
        item { OutlinedTextField(url, { url = it }, label = { Text("Backend URL") }, modifier = Modifier.fillMaxWidth()) }
        item {
            OutlinedTextField(
                token, { token = it },
                label = { Text("Backend Bearer Token (optional)") },
                visualTransformation = PasswordVisualTransformation(),
                modifier = Modifier.fillMaxWidth()
            )
            if (state.authTokenMasked.isNotBlank()) Text("Stored token: ${state.authTokenMasked}", fontSize = 11.sp, color = EmeraldOk)
        }
        item {
            OutlinedTextField(
                personalKey, { personalKey = it },
                label = { Text("Optional Personal Direct Gemini Key (Keystore)") },
                visualTransformation = PasswordVisualTransformation(),
                modifier = Modifier.fillMaxWidth()
            )
            Text("Warning: On-device API keys should only be used for personal testing, never shared APKs.", fontSize = 11.sp, color = AmberWarn)
        }
        item {
            OutlinedTextField(template, { template = it }, label = { Text("Default Template ID") }, modifier = Modifier.fillMaxWidth())
        }
        item {
            Button(onClick = { onSave(url, token, personalKey, template); token = ""; personalKey = "" }, modifier = Modifier.fillMaxWidth()) {
                Text("Save Encrypted Settings")
            }
        }
    }
}

@Composable
fun PrivacyScreen(
    state: MainUiState,
    onSetConsent: (Boolean) -> Unit,
    onWipeAll: () -> Unit
) {
    val consented = state.privacy?.externalAiConsent == true
    LazyColumn(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item { Text("Privacy & Data Management", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold) }
        item {
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("External AI Processing Consent", fontWeight = FontWeight.Bold)
                    Text("When enabled, relevant resume text is transmitted over HTTPS to your configured provider. Keep disabled for strict local-only mode.", fontSize = 12.sp, color = Color.Gray)
                    Button(onClick = { onSetConsent(!consented) }) {
                        Text(if (consented) "Revoke External AI Consent" else "Grant External AI Consent")
                    }
                }
            }
        }
        item {
            Button(
                onClick = onWipeAll,
                colors = ButtonDefaults.buttonColors(containerColor = RoseBad),
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Delete All Data & Clear Keystore")
            }
        }
    }
}
