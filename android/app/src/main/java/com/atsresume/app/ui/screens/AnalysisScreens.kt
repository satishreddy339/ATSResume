package com.atsresume.app.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.atsresume.app.ui.MainUiState
import com.atsresume.app.ui.theme.AmberWarn
import com.atsresume.app.ui.theme.EmeraldOk
import com.atsresume.app.ui.theme.IndigoPrimary
import com.atsresume.app.ui.theme.RoseBad

@Composable
fun ResumeAnalysisScreen(state: MainUiState) {
    val rep = state.analysis
    if (rep == null) {
        EmptyState("No analysis yet. Upload a resume or load the sample scenario.")
        return
    }
    LazyColumn(modifier = Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Text("Resume Analysis", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(4.dp))
            Text(rep.disclaimer, fontSize = 11.sp, color = AmberWarn)
        }
        item {
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(16.dp)) {
                    Text("Overall Score", color = Color.Gray, fontSize = 12.sp)
                    Text("${rep.overallScore.toInt()} / 100", fontSize = 32.sp, fontWeight = FontWeight.Bold, color = IndigoPrimary)
                    Text("Confidence: ${rep.confidenceLevel.uppercase()}", fontSize = 12.sp)
                }
            }
        }
        items(rep.dimensions) { d ->
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(14.dp)) {
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                        Text(d.label, fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                        Text("${d.score.toInt()}%", fontWeight = FontWeight.Bold, color = scoreTint(d.score))
                    }
                    Spacer(Modifier.height(6.dp))
                    LinearProgressIndicator(
                        progress = { (d.score / 100.0).toFloat().coerceIn(0f, 1f) },
                        modifier = Modifier.fillMaxWidth().height(8.dp),
                        color = scoreTint(d.score)
                    )
                    Spacer(Modifier.height(4.dp))
                    Text(d.explanation, fontSize = 12.sp, color = Color.Gray)
                }
            }
        }
    }
}

@Composable
fun AtsCompatibilityDashboardScreen(state: MainUiState) {
    val profiles = state.analysis?.atsProfiles.orEmpty()
    if (profiles.isEmpty()) {
        EmptyState("Run an analysis to evaluate 13 ATS compatibility profiles.")
        return
    }
    LazyColumn(modifier = Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Text("13 ATS Compatibility Profiles", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
            Text("Heuristic profiles — not official integrations or pass guarantees.", fontSize = 11.sp, color = Color.Gray)
        }
        items(profiles) { p ->
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(14.dp)) {
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                        Column {
                            Text(p.name, fontWeight = FontWeight.Bold)
                            Text("Risk: ${p.riskLevel.uppercase()}", fontSize = 11.sp, color = scoreTint(p.compatibilityScore))
                        }
                        Text("${p.compatibilityScore.toInt()}%", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = scoreTint(p.compatibilityScore))
                    }
                    p.keyIssues.forEach { issue ->
                        Text("• $issue", fontSize = 12.sp, color = RoseBad)
                    }
                }
            }
        }
    }
}

@Composable
fun MissingKeywordsScreen(state: MainUiState) {
    val kd = state.analysis?.keywordDensity
    if (kd == null) {
        EmptyState("Attach a target Job Description to detect missing keywords.")
        return
    }
    LazyColumn(modifier = Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item { Text("Missing Keywords & Gaps", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold) }
        item {
            Card(Modifier.fillMaxWidth()) {
                Row(Modifier.fillMaxWidth().padding(14.dp), horizontalArrangement = Arrangement.SpaceEvenly) {
                    MetricCol("Exact", kd.exactMatchCount.toString(), EmeraldOk)
                    MetricCol("Semantic", kd.semanticMatchCount.toString(), IndigoPrimary)
                    MetricCol("Related", kd.relatedSkillCount.toString(), AmberWarn)
                    MetricCol("Missing", kd.missingCount.toString(), RoseBad)
                }
            }
        }
        items(kd.missingKeywords) { kw ->
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(12.dp)) {
                    Text(kw, fontWeight = FontWeight.Bold, color = RoseBad)
                    Text("Genuine gap — only add if you actually have hands-on experience.", fontSize = 11.sp, color = Color.Gray)
                }
            }
        }
    }
}

@Composable
fun FormattingIssuesScreen(state: MainUiState) {
    val issues = state.analysis?.issues.orEmpty()
    LazyColumn(modifier = Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item { Text("Formatting & Parsing Issues", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold) }
        if (issues.isEmpty()) {
            item { EmptyState("No formatting or parsing hazards detected!") }
        } else {
            items(issues) { i ->
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(14.dp)) {
                        Text("[${i.severity.uppercase()}] ${i.title}", fontWeight = FontWeight.Bold)
                        Spacer(Modifier.height(4.dp))
                        Text(i.description, fontSize = 12.sp)
                        Spacer(Modifier.height(4.dp))
                        Text("Fix: ${i.recommendation}", fontSize = 12.sp, color = IndigoPrimary)
                    }
                }
            }
        }
    }
}

@Composable
fun ExperienceOptimizationScreen(state: MainUiState) {
    val findings = state.analysis?.achievementFindings.orEmpty()
    LazyColumn(modifier = Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item { Text("Experience Optimization", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold) }
        if (findings.isEmpty()) {
            item { EmptyState("No passive phrasing or weak bullet findings flagged yet.") }
        } else {
            items(findings) { f ->
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(14.dp)) {
                        Text(f["type"]?.replace("_", " ")?.uppercase() ?: "SUGGESTION", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = AmberWarn)
                        Text(f["bullet"].orEmpty(), fontSize = 13.sp, modifier = Modifier.padding(vertical = 4.dp))
                        Text("Tip: ${f["recommendation"].orEmpty()}", fontSize = 12.sp, color = IndigoPrimary)
                    }
                }
            }
        }
    }
}

@Composable
fun MetricCol(label: String, value: String, color: Color) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Text(value, fontSize = 20.sp, fontWeight = FontWeight.Bold, color = color)
        Text(label, fontSize = 11.sp, color = Color.Gray)
    }
}

@Composable
fun EmptyState(msg: String) {
    Box(Modifier.fillMaxSize().padding(24.dp), contentAlignment = Alignment.Center) {
        Text(msg, color = Color.Gray)
    }
}

fun scoreTint(score: Double): Color = when {
    score >= 82.0 -> EmeraldOk
    score >= 62.0 -> AmberWarn
    else -> RoseBad
}
