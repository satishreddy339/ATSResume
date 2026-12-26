package com.atsresume.app.data.repository

import android.content.Context
import com.atsresume.app.data.local.AppDatabase
import com.atsresume.app.data.local.CachedResumeEntity
import com.atsresume.app.data.model.*
import com.atsresume.app.data.remote.ATSResumeApi
import com.atsresume.app.data.remote.ApiClientFactory
import com.atsresume.app.data.security.CredentialStore
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.File

class ResumeRepository(private val context: Context) {
    val credentials = CredentialStore(context)
    private val dao = AppDatabase.getInstance(context).resumeCacheDao()

    private fun api(): ATSResumeApi = ApiClientFactory.create(credentials.backendUrl, credentials.authToken)

    val cachedHistory: Flow<List<CachedResumeEntity>> = dao.observeAll()

    suspend fun checkHealth(): HealthResponse = api().health()

    suspend fun loadSample(): SampleResponse = api().loadSample().also {
        dao.upsert(
            CachedResumeEntity(
                id = it.resume.id,
                label = it.resume.label,
                targetRole = it.resume.targetRole,
                isMaster = it.resume.isMaster,
                lastScore = it.analysis.overallScore,
                updatedAt = it.resume.updatedAt
            )
        )
    }

    suspend fun uploadResumeBytes(filename: String, mimeType: String, bytes: ByteArray, label: String): ParsedResumeDocument {
        val body = bytes.toRequestBody(mimeType.toMediaTypeOrNull())
        val part = MultipartBody.Part.createFormData("file", filename, body)
        val lbl = label.toRequestBody("text/plain".toMediaTypeOrNull())
        val doc = api().uploadResume(part, lbl)
        dao.upsert(CachedResumeEntity(doc.id, doc.label, doc.targetRole, doc.isMaster, null, doc.updatedAt))
        return doc
    }

    suspend fun pasteResume(text: String, label: String): ParsedResumeDocument {
        val doc = api().pasteResume(PasteResumeReq(text = text, label = label))
        dao.upsert(CachedResumeEntity(doc.id, doc.label, doc.targetRole, doc.isMaster, null, doc.updatedAt))
        return doc
    }

    suspend fun syncResumes(): List<ParsedResumeDocument> {
        val list = api().listResumes()
        dao.upsertAll(list.map { CachedResumeEntity(it.id, it.label, it.targetRole, it.isMaster, null, it.updatedAt) })
        return list
    }

    suspend fun pasteJob(text: String, title: String): JobDescriptionAnalysis = api().pasteJob(PasteJobReq(text, title))

    suspend fun analyze(resumeId: String, jobId: String?): ATSAnalysisReport = api().runAnalysis(AnalyzeReq(resumeId, jobId)).also { rep ->
        dao.upsert(CachedResumeEntity(resumeId, "Analyzed Resume", "", true, rep.overallScore, System.currentTimeMillis().toString()))
    }

    suspend fun getAiStatus(): AIProviderStatus = api().getAiStatus()

    suspend fun saveAiConfig(req: AiConfigReq): AIProviderStatus = api().saveAiConfig(req)

    suspend fun testAi(): ConnectionTestResponse = api().testAiConnection()

    suspend fun reconstruct(resumeId: String, jobId: String?, useAi: Boolean): ReconstructionResult =
        api().reconstruct(ReconstructReq(resumeId, jobId, useAi))

    suspend fun updateProposal(proposalId: String, status: String): ChangeProposal =
        api().updateProposal(proposalId, ProposalStatusReq(status))

    suspend fun generateExport(resumeId: String, masterId: String?, jobId: String?, templateId: String, formatStyle: String): DocumentValidationReport =
        api().generateExport(BuildReq(resumeId, masterId, jobId, templateId, formatStyle))

    suspend fun downloadExportToCache(relativePath: String, targetFileName: String): File = withContext(Dispatchers.IO) {
        val url = "${credentials.backendUrl.trimEnd('/')}${if (relativePath.startsWith("/")) relativePath else "/$relativePath"}"
        val body = api().downloadFile(url)
        val exportsDir = File(context.cacheDir, "exports").apply { mkdirs() }
        val file = File(exportsDir, targetFileName)
        body.byteStream().use { input ->
            file.outputStream().use { output -> input.copyTo(output) }
        }
        file
    }

    suspend fun getPrivacyStatus(): PrivacyStatus = api().getPrivacyStatus()

    suspend fun updateConsent(granted: Boolean, provider: String): PrivacyStatus =
        api().updateConsent(ConsentReq(granted, provider, granted))

    suspend fun wipeAllData() {
        runCatching { api().deleteAllData() }
        dao.clearAll()
        credentials.clearSecrets()
        File(context.cacheDir, "exports").deleteRecursively()
    }
}
