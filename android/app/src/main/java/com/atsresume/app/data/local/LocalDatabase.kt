package com.atsresume.app.data.local

import android.content.Context
import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.Room
import androidx.room.RoomDatabase
import kotlinx.coroutines.flow.Flow

@Entity(tableName = "cached_resumes")
data class CachedResumeEntity(
    @PrimaryKey val id: String,
    val label: String,
    val targetRole: String,
    val isMaster: Boolean,
    val lastScore: Double?,
    val updatedAt: String
)

@Dao
interface ResumeCacheDao {
    @Query("SELECT * FROM cached_resumes ORDER BY updatedAt DESC")
    fun observeAll(): Flow<List<CachedResumeEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsert(entity: CachedResumeEntity)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertAll(entities: List<CachedResumeEntity>)

    @Query("DELETE FROM cached_resumes WHERE id = :id")
    suspend fun deleteById(id: String)

    @Query("DELETE FROM cached_resumes")
    suspend fun clearAll()
}

@Database(entities = [CachedResumeEntity::class], version = 1, exportSchema = false)
abstract class AppDatabase : RoomDatabase() {
    abstract fun resumeCacheDao(): ResumeCacheDao

    companion object {
        @Volatile private var INSTANCE: AppDatabase? = null

        fun getInstance(context: Context): AppDatabase {
            return INSTANCE ?: synchronized(this) {
                INSTANCE ?: Room.databaseBuilder(
                    context.applicationContext,
                    AppDatabase::class.java,
                    "atsresume_local.db"
                ).build().also { INSTANCE = it }
            }
        }
    }
}
