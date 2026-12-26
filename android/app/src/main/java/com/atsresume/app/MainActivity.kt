package com.atsresume.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import com.atsresume.app.ui.MainViewModel
import com.atsresume.app.ui.screens.*
import com.atsresume.app.ui.theme.ATSResumeTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            ATSResumeTheme {
                ATSResumeNavRoot()
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ATSResumeNavRoot(vm: MainViewModel = viewModel()) {
    val navController = rememberNavController()
    val state by vm.state.collectAsState()
    val history by vm.cachedHistory.collectAsState()
    val backStack by navController.currentBackStackEntryAsState()
    val currentRoute = backStack?.destination?.route ?: "splash"
    val snackbarHostState = remember { SnackbarHostState() }

    LaunchedEffect(state.message, state.error) {
        val txt = state.error ?: state.message
        if (!txt.isNullOrBlank()) {
            snackbarHostState.showSnackbar(txt)
            vm.clearBanner()
        }
    }

    Scaffold(
        snackbarHost = { SnackbarHost(snackbarHostState) },
        topBar = {
            if (currentRoute != "splash") {
                TopAppBar(
                    title = { Text("ATSResume") },
                    navigationIcon = {
                        if (currentRoute != "home") {
                            IconButton(onClick = { navController.popBackStack() }) {
                                Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                            }
                        }
                    }
                )
            }
        }
    ) { innerPadding ->
        Box(Modifier.padding(innerPadding).fillMaxSize()) {
            if (state.loading) {
                LinearProgressIndicator(Modifier.fillMaxWidth())
            }
            NavHost(navController = navController, startDestination = "splash") {
                composable("splash") {
                    SplashScreen {
                        navController.navigate("home") {
                            popUpTo("splash") { inclusive = true }
                        }
                    }
                }
                composable("home") {
                    HomeDashboardScreen(
                        state = state,
                        onNavigate = { route -> navController.navigate(route) },
                        onLoadSample = { vm.loadSample() },
                        onRefresh = { vm.refreshConnection() }
                    )
                }
                composable("upload_resume") {
                    UploadResumeScreen(
                        state = state,
                        onPickFile = { uri, lbl -> vm.uploadResumeFromUri(uri, lbl) },
                        onPaste = { txt, lbl -> vm.pasteResume(txt, lbl) }
                    )
                }
                composable("paste_jd") {
                    PasteJobDescriptionScreen(state = state) { txt, title -> vm.submitJobDescription(txt, title) }
                }
                composable("ai_config") {
                    AiProviderConfigScreen(
                        state = state,
                        onSave = { p, m, k, clr -> vm.configureAi(p, m, k, clr) },
                        onTest = { vm.testAi() }
                    )
                }
                composable("resume_analysis") { ResumeAnalysisScreen(state) }
                composable("ats_dashboard") { AtsCompatibilityDashboardScreen(state) }
                composable("missing_keywords") { MissingKeywordsScreen(state) }
                composable("formatting_issues") { FormattingIssuesScreen(state) }
                composable("experience_opt") { ExperienceOptimizationScreen(state) }
                composable("reconstruction") { ReconstructionScreen(state) { vm.reconstruct(it) } }
                composable("resume_preview") { ResumePreviewScreen(state) }
                composable("compare_diff") { BeforeAfterScreen(state) { id, st -> vm.updateProposal(id, st) } }
                composable("export_resume") {
                    ExportResumeScreen(
                        state = state,
                        onGenerate = { t, s -> vm.generateExport(t, s) },
                        onShareFormat = { fmt -> vm.downloadAndShare(fmt) }
                    )
                }
                composable("version_history") { VersionHistoryScreen(history) }
                composable("settings") {
                    SettingsScreen(state) { u, tok, pk, tpl -> vm.saveConnectionSettings(u, tok, pk, tpl) }
                }
                composable("privacy") {
                    PrivacyScreen(state, onSetConsent = { vm.setConsent(it) }, onWipeAll = { vm.wipeAll() })
                }
            }
        }
    }
}
