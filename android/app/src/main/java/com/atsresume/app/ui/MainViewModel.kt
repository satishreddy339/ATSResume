package com.atsresume.app.ui

import android.app.Application
import android.net.Uri
import android.provider.OpenableColumns
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.atsresume.app.data.local.CachedResumeEntity
import com.atsresume.app.data.model.*
import com.atsresume.app.data.repository.ResumeRepository
import com.atsresume.app.services.FileShareHelper
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class MainUiState(
    val loading: Boolean = false,
    val message: String? = null,
    val error: String? = null,
    val backendOnline: Boolean = false,
    val ocrAvailable: Boolean = false,
    val backendUrl: String = "",
    val authTokenMasked: String = "",
    val personalGeminiMasked: String = "",
    val defaultTemplate: String = "minimal_ats",
    val resumes: List<ParsedResumeDocument> = emptyList(),
    val activeResume: ParsedResumeDocument? = null,
    val activeJob: JobDescriptionAnalysis? = null,
    val analysis: ATSAnalysisReport? = null,
    val aiStatus: AIProviderStatus? = null,
    val reconstruction: ReconstructionResult? = null,
    val proposals: List<ChangeProposal> = emptyList(),
    val validation: DocumentValidationReport? = null,
    val privacy: PrivacyStatus? = null
)

class MainViewModel(application: Application) : AndroidViewModel(application) {
    private val repo = ResumeRepository(application)

    private val _state = MutableStateFlow(
        MainUiState(
            backendUrl = repo.credentials.backendUrl,
            authTokenMasked = repo.credentials.maskedKey(repo.credentials.authToken),
            personalGeminiMasked = repo.credentials.maskedKey(repo.credentials.personalGeminiKey),
            defaultTemplate = repo.credentials.defaultTemplate
        )
    )
    val state: StateFlow<MainUiState> = _state

    val cachedHistory: StateFlow<List<CachedResumeEntity>> = repo.cachedHistory
        .stateIn(viewModelScope, SharingStarted.Lazily, emptyList())

    init {
        refreshConnection()
    }

    fun clearBanner() = _state.update { it.copy(message = null, error = null) }

    fun refreshConnection() = viewModelScope.launch {
        runCatching {
            val h = repo.checkHealth()
            val ai = repo.getAiStatus()
            val p = repo.getPrivacyStatus()
            val list = repo.syncResumes()
            _state.update {
                it.copy(
                    backendOnline = h.status == "ok",
                    ocrAvailable = h.ocrAvailable,
                    aiStatus = ai,
                    privacy = p,
                    resumes = list,
                    error = null
                )
            }
        }.onFailure { err ->
            _state.update { it.copy(backendOnline = false, error = "Backend offline (${repo.credentials.backendUrl}): ${err.message}") }
        }
    }

    fun saveConnectionSettings(url: String, token: String, personalGeminiKey: String, template: String) {
        repo.credentials.backendUrl = url
        if (token.isNotBlank()) repo.credentials.authToken = token
        if (personalGeminiKey.isNotBlank()) repo.credentials.personalGeminiKey = personalGeminiKey
        repo.credentials.defaultTemplate = template
        _state.update {
            it.copy(
                backendUrl = repo.credentials.backendUrl,
                authTokenMasked = repo.credentials.maskedKey(repo.credentials.authToken),
                personalGeminiMasked = repo.credentials.maskedKey(repo.credentials.personalGeminiKey),
                defaultTemplate = template,
                message = "Saved encrypted settings via Android Keystore."
            )
        }
        refreshConnection()
    }

    fun loadSample() = viewModelScope.launch {
        _state.update { it.copy(loading = true, error = null) }
        runCatching { repo.loadSample() }
            .onSuccess { res ->
                _state.update {
                    it.copy(
                        loading = false,
                        backendOnline = true,
                        activeResume = res.resume,
                        activeJob = res.job,
                        analysis = res.analysis,
                        message = "Loaded 9.5-yr Cloud/DevOps FinTech sample!"
                    )
                }
            }
            .onFailure { e -> _state.update { it.copy(loading = false, error = e.message) } }
    }

    fun uploadResumeFromUri(uri: Uri, label: String) = viewModelScope.launch {
        _state.update { it.copy(loading = true, error = null) }
        runCatching {
            val cr = getApplication<Application>().contentResolver
            val mime = cr.getType(uri) ?: "application/octet-stream"
            val name = cr.query(uri, null, null, null, null)?.use { c ->
                val idx = c.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                if (c.moveToFirst() && idx >= 0) c.getString(idx) else "resume.pdf"
            } ?: "resume.pdf"
            val bytes = cr.openInputStream(uri)?.use { it.readBytes() } ?: error("Cannot read selected file")
            val doc = repo.uploadResumeBytes(name, mime, bytes, label.ifBlank { name })
            val rep = repo.analyze(doc.id, _state.value.activeJob?.id)
            doc to rep
        }.onSuccess { (doc, rep) ->
            _state.update { it.copy(loading = false, activeResume = doc, analysis = rep, message = "Uploaded & analyzed ${doc.metadata.filename}!") }
        }.onFailure { e -> _state.update { it.copy(loading = false, error = e.message) } }
    }

    fun pasteResume(text: String, label: String) = viewModelScope.launch {
        _state.update { it.copy(loading = true, error = null) }
        runCatching {
            val doc = repo.pasteResume(text, label.ifBlank { "Master Resume" })
            val rep = repo.analyze(doc.id, _state.value.activeJob?.id)
            doc to rep
        }.onSuccess { (doc, rep) ->
            _state.update { it.copy(loading = false, activeResume = doc, analysis = rep, message = "Resume parsed & analyzed!") }
        }.onFailure { e -> _state.update { it.copy(loading = false, error = e.message) } }
    }

    fun submitJobDescription(text: String, title: String) = viewModelScope.launch {
        _state.update { it.copy(loading = true, error = null) }
        runCatching {
            val jd = repo.pasteJob(text, title)
            val rep = _state.value.activeResume?.let { repo.analyze(it.id, jd.id) }
            jd to rep
        }.onSuccess { (jd, rep) ->
            _state.update { it.copy(loading = false, activeJob = jd, analysis = rep ?: it.analysis, message = "Analyzed JD: ${jd.title}") }
        }.onFailure { e -> _state.update { it.copy(loading = false, error = e.message) } }
    }

    fun configureAi(provider: String, model: String, key: String, clearKey: Boolean = false) = viewModelScope.launch {
        _state.update { it.copy(loading = true, error = null) }
        runCatching { repo.saveAiConfig(AiConfigReq(provider, model, key.ifBlank { null }, clearApiKey = clearKey)) }
            .onSuccess { st -> _state.update { it.copy(loading = false, aiStatus = st, message = "AI provider updated: ${st.provider}") } }
            .onFailure { e -> _state.update { it.copy(loading = false, error = e.message) } }
    }

    fun testAi() = viewModelScope.launch {
        _state.update { it.copy(loading = true, error = null) }
        runCatching { repo.testAi() }
            .onSuccess { r -> _state.update { it.copy(loading = false, message = r.message) } }
            .onFailure { e -> _state.update { it.copy(loading = false, error = e.message) } }
    }

    fun reconstruct(useAi: Boolean) = viewModelScope.launch {
        val rid = _state.value.activeResume?.id ?: return@launch
        _state.update { it.copy(loading = true, error = null) }
        runCatching { repo.reconstruct(rid, _state.value.activeJob?.id, useAi) }
            .onSuccess { res ->
                _state.update { it.copy(loading = false, reconstruction = res, proposals = res.proposals, message = "Created version with ${res.proposals.size} proposals.") }
            }
            .onFailure { e -> _state.update { it.copy(loading = false, error = e.message) } }
    }

    fun updateProposal(id: String, status: String) = viewModelScope.launch {
        runCatching { repo.updateProposal(id, status) }
            .onSuccess { updated ->
                _state.update { st -> st.copy(proposals = st.proposals.map { if (it.id == id) updated else it }) }
            }
    }

    fun generateExport(templateId: String, formatStyle: String) = viewModelScope.launch {
        val targetId = _state.value.reconstruction?.newVersionId ?: _state.value.activeResume?.id ?: return@launch
        val masterId = _state.value.activeResume?.id
        _state.update { it.copy(loading = true, error = null) }
        runCatching { repo.generateExport(targetId, masterId, _state.value.activeJob?.id, templateId, formatStyle) }
            .onSuccess { valRep ->
                _state.update { it.copy(loading = false, validation = valRep, message = if (valRep.overallValidated) "DOCX, PDF & TXT validated!" else "Generated with warnings.") }
            }
            .onFailure { e -> _state.update { it.copy(loading = false, error = e.message) } }
    }

    fun downloadAndShare(fmt: String) = viewModelScope.launch {
        val valRep = _state.value.validation ?: return@launch
        val rel = valRep.files[fmt] ?: return@launch
        val mime = when (fmt) {
            "docx" -> "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            "pdf" -> "application/pdf"
            else -> "text/plain"
        }
        _state.update { it.copy(loading = true, error = null) }
        runCatching { repo.downloadExportToCache(rel, "ATS_Resume_${valRep.exportId.take(8)}.$fmt") }
            .onSuccess { file ->
                _state.update { it.copy(loading = false, message = "Ready: ${file.name}") }
                FileShareHelper.shareFile(getApplication(), file, mime)
            }
            .onFailure { e -> _state.update { it.copy(loading = false, error = e.message) } }
    }

    fun setConsent(granted: Boolean) = viewModelScope.launch {
        val prov = _state.value.aiStatus?.provider ?: "gemini"
        runCatching { repo.updateConsent(granted, prov) }
            .onSuccess { p -> _state.update { it.copy(privacy = p, message = if (granted) "External AI consent enabled." else "Local-only mode enforced.") } }
            .onFailure { e -> _state.update { it.copy(error = e.message) } }
    }

    fun wipeAll() = viewModelScope.launch {
        repo.wipeAllData()
        _state.update {
            MainUiState(
                backendUrl = repo.credentials.backendUrl,
                message = "All local data, cache, and Keystore credentials wiped."
            )
        }
    }
}
