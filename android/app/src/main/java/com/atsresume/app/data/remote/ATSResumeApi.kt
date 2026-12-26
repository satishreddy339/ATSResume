package com.atsresume.app.data.remote

import com.atsresume.app.data.model.*
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.RequestBody
import okhttp3.ResponseBody
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.*
import java.util.concurrent.TimeUnit

interface ATSResumeApi {
    @GET("api/health")
    suspend fun health(): HealthResponse

    @POST("api/sample/load")
    suspend fun loadSample(): SampleResponse

    @Multipart
    @POST("api/resumes/upload")
    suspend fun uploadResume(
        @Part file: MultipartBody.Part,
        @Part("label") label: RequestBody
    ): ParsedResumeDocument

    @POST("api/resumes/paste")
    suspend fun pasteResume(@Body req: PasteResumeReq): ParsedResumeDocument

    @GET("api/resumes")
    suspend fun listResumes(): List<ParsedResumeDocument>

    @DELETE("api/resumes/{id}")
    suspend fun deleteResume(@Path("id") id: String): Map<String, Any>

    @POST("api/jobs/paste")
    suspend fun pasteJob(@Body req: PasteJobReq): JobDescriptionAnalysis

    @POST("api/analysis/run")
    suspend fun runAnalysis(@Body req: AnalyzeReq): ATSAnalysisReport

    @GET("api/ai/status")
    suspend fun getAiStatus(): AIProviderStatus

    @POST("api/ai/config")
    suspend fun saveAiConfig(@Body req: AiConfigReq): AIProviderStatus

    @POST("api/ai/test")
    suspend fun testAiConnection(): ConnectionTestResponse

    @POST("api/ai/reconstruct")
    suspend fun reconstruct(@Body req: ReconstructReq): ReconstructionResult

    @PATCH("api/ai/proposals/{id}")
    suspend fun updateProposal(@Path("id") id: String, @Body req: ProposalStatusReq): ChangeProposal

    @POST("api/builder/generate")
    suspend fun generateExport(@Body req: BuildReq): DocumentValidationReport

    @Streaming
    @GET
    suspend fun downloadFile(@Url fullUrl: String): ResponseBody

    @GET("api/privacy/status")
    suspend fun getPrivacyStatus(): PrivacyStatus

    @POST("api/privacy/consent")
    suspend fun updateConsent(@Body req: ConsentReq): PrivacyStatus

    @DELETE("api/privacy/all")
    suspend fun deleteAllData(): Map<String, Any>
}

object ApiClientFactory {
    fun create(baseUrl: String, bearerToken: String): ATSResumeApi {
        val normalized = baseUrl.trim().trimEnd('/') + "/"
        val client = OkHttpClient.Builder()
            .connectTimeout(15, TimeUnit.SECONDS)
            .readTimeout(90, TimeUnit.SECONDS)
            .writeTimeout(60, TimeUnit.SECONDS)
            .addInterceptor { chain ->
                val reqBuilder = chain.request().newBuilder()
                if (bearerToken.isNotBlank()) {
                    reqBuilder.header("Authorization", "Bearer $bearerToken")
                }
                chain.proceed(reqBuilder.build())
            }
            .build()

        return Retrofit.Builder()
            .baseUrl(normalized)
            .client(client)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(ATSResumeApi::class.java)
    }
}
