package com.atsresume.app

import com.atsresume.app.data.model.ATSAnalysisReport
import com.atsresume.app.data.model.HealthResponse
import com.google.gson.Gson
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class ModelSerializationTest {
    private val gson = Gson()

    @Test
    fun parsesHealthResponse() {
        val json = """{"status":"ok","version":"1.0.0","ocr_available":true,"auth_required":false}"""
        val h = gson.fromJson(json, HealthResponse::class.java)
        assertEquals("ok", h.status)
        assertTrue(h.ocrAvailable)
    }

    @Test
    fun parsesAnalysisReportScore() {
        val json = """{"id":"a1","resume_id":"r1","overall_score":86.5,"confidence_level":"high","dimensions":[],"issues":[],"ats_profiles":[]}"""
        val rep = gson.fromJson(json, ATSAnalysisReport::class.java)
        assertEquals(86.5, rep.overallScore, 0.01)
        assertEquals("high", rep.confidenceLevel)
    }
}
