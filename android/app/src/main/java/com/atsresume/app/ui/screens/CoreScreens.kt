package com.atsresume.app.ui.screens

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.atsresume.app.ui.MainUiState
import com.atsresume.app.ui.theme.EmeraldOk
import com.atsresume.app.ui.theme.IndigoPrimary
import com.atsresume.app.ui.theme.RoseBad
import com.atsresume.app.ui.theme.SlateDark
import kotlinx.coroutines.delay

@Composable
fun SplashScreen(onFinished: () -> Unit) {
    LaunchedEffect(Unit) {
        delay(900)
        onFinished()
    }
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(SlateDark),
        contentAlignment = Alignment.Center
    ) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Surface(shape = RoundedCornerShape(18.dp), color = IndigoPrimary, modifier = Modifier.size(72.dp)) {
                Box(contentAlignment = Alignment.Center) {
                    Text("AR", color = Color.White, fontSize = 28.sp, fontWeight = FontWeight.Bold)
                }
            }
            Spacer(Modifier.height(16.dp))
            Text("ATSResume", color = Color.White, fontSize = 26.sp, fontWeight = FontWeight.Bold)
            Text("Local-First · Gemini-First · Zero Fabrication", color = Color(0xFF94A3B8), fontSize = 13.sp)
        }
    }
}

@Composable
fun HomeDashboardScreen(
    state: MainUiState,
    onNavigate: (String) -> Unit,
    onLoadSample: () -> Unit,
    onRefresh: () -> Unit
) {
    val quickActions: List<Triple<String, String, ImageVector>> = listOf(
        Triple("upload_resume", "Upload Resume", Icons.Default.UploadFile),
        Triple("paste_jd", "Job Description", Icons.Default.Description),
        Triple("resume_analysis", "Resume Analysis", Icons.Default.Analytics),
        Triple("ats_dashboard", "13 ATS Profiles", Icons.Default.Assessment),
        Triple("missing_keywords", "Missing Keywords", Icons.Default.Search),
        Triple("formatting_issues", "Formatting Issues", Icons.Default.Warning),
        Triple("experience_opt", "Experience Opt.", Icons.Default.EditNote),
        Triple("reconstruction", "Reconstruct", Icons.Default.AutoAwesome),
        Triple("compare_diff", "Before vs After", Icons.Default.Compare),
        Triple("resume_preview", "Preview", Icons.Default.Visibility),
        Triple("export_resume", "Export DOCX/PDF", Icons.Default.Download),
        Triple("version_history", "Version History", Icons.Default.History),
        Triple("ai_config", "AI Providers", Icons.Default.SmartToy),
        Triple("privacy", "Privacy & Data", Icons.Default.Lock),
        Triple("settings", "Settings", Icons.Default.Settings)
    )

    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        item {
            Card(colors = CardDefaults.cardColors(containerColor = SlateDark), shape = RoundedCornerShape(16.dp)) {
                Column(Modifier.padding(18.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween, modifier = Modifier.fillMaxWidth()) {
                        Text("ATSResume Platform", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 20.sp)
                        AssistChip(
                            onClick = onRefresh,
                            label = { Text(if (state.backendOnline) "Backend Online" else "Offline", fontSize = 11.sp) },
                            colors = AssistChipDefaults.assistChipColors(
                                containerColor = if (state.backendOnline) EmeraldOk else RoseBad,
                                labelColor = Color.White
                            )
                        )
                    }
                    Spacer(Modifier.height(6.dp))
                    Text(
                        "Upload, analyze against 13 ATS profiles, tailor with Gemini, and export validated DOCX & searchable PDF.",
                        color = Color(0xFFCBD5E1), fontSize = 13.sp
                    )
                    Spacer(Modifier.height(12.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Button(onClick = { onNavigate("upload_resume") }) {
                            Text("Upload Resume")
                        }
                        OutlinedButton(
                            onClick = onLoadSample,
                            colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)
                        ) {
                            Text("Load Sample Demo")
                        }
                    }
                }
            }
        }

        if (state.analysis != null) {
            item {
                Card(modifier = Modifier.fillMaxWidth()) {
                    Row(
                        modifier = Modifier.fillMaxWidth().padding(16.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Column {
                            Text("Latest ATS Score", style = MaterialTheme.typography.labelMedium, color = Color.Gray)
                            Text(
                                "${state.analysis.overallScore.toInt()} / 100",
                                fontSize = 28.sp,
                                fontWeight = FontWeight.Bold,
                                color = IndigoPrimary
                            )
                            Text(
                                "${state.analysis.issues.size} issue(s) · ${state.analysis.atsProfiles.size} profiles checked",
                                fontSize = 12.sp,
                                color = Color.Gray
                            )
                        }
                        Button(onClick = { onNavigate("ats_dashboard") }) {
                            Text("View Details")
                        }
                    }
                }
            }
        }

        items(quickActions.chunked(2)) { row ->
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                row.forEach { (route, title, icon) ->
                    Card(
                        modifier = Modifier.weight(1f).clickable { onNavigate(route) }
                    ) {
                        Row(
                            modifier = Modifier.padding(14.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            Icon(icon, contentDescription = title, tint = IndigoPrimary)
                            Text(title, fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
                        }
                    }
                }
                if (row.size == 1) Spacer(Modifier.weight(1f))
            }
        }
    }
}

@Composable
fun UploadResumeScreen(
    state: MainUiState,
    onPickFile: (android.net.Uri, String) -> Unit,
    onPaste: (String, String) -> Unit
) {
    var label by remember { mutableStateOf("Master Resume") }
    var text by remember { mutableStateOf("") }
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) onPickFile(uri, label)
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        item { Text("Upload Resume", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold) }
        item {
            OutlinedTextField(
                value = label,
                onValueChange = { label = it },
                label = { Text("Resume Label") },
                modifier = Modifier.fillMaxWidth()
            )
        }
        item {
            Button(
                onClick = {
                    picker.launch(arrayOf(
                        "application/pdf",
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        "text/plain",
                        "application/rtf",
                        "image/*"
                    ))
                },
                enabled = !state.loading,
                modifier = Modifier.fillMaxWidth()
            ) {
                Icon(Icons.Default.UploadFile, null)
                Spacer(Modifier.width(8.dp))
                Text("Select PDF / DOCX / TXT / RTF / Image (SAF)")
            }
        }
        item {
            HorizontalDivider()
            Spacer(Modifier.height(6.dp))
            Text("Or Paste Resume Text", fontWeight = FontWeight.SemiBold)
            Spacer(Modifier.height(6.dp))
            OutlinedTextField(
                value = text,
                onValueChange = { text = it },
                modifier = Modifier.fillMaxWidth().height(200.dp),
                placeholder = { Text("Paste resume content here...") }
            )
        }
        item {
            Button(
                onClick = { onPaste(text, label) },
                enabled = !state.loading && text.isNotBlank(),
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Parse & Analyze Pasted Resume")
            }
        }
    }
}

@Composable
fun PasteJobDescriptionScreen(
    state: MainUiState,
    onSubmit: (String, String) -> Unit
) {
    var title by remember { mutableStateOf("") }
    var text by remember { mutableStateOf("") }
    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        item { Text("Target Job Description", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold) }
        item {
            OutlinedTextField(
                value = title,
                onValueChange = { title = it },
                label = { Text("Role Title (optional)") },
                modifier = Modifier.fillMaxWidth()
            )
        }
        item {
            OutlinedTextField(
                value = text,
                onValueChange = { text = it },
                label = { Text("Paste Job Description") },
                modifier = Modifier.fillMaxWidth().height(260.dp)
            )
        }
        item {
            Button(
                onClick = { onSubmit(text, title) },
                enabled = !state.loading && text.isNotBlank(),
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Analyze JD & Match Keywords")
            }
        }
    }
}
