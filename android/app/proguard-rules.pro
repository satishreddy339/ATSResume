# Keep Retrofit & Gson models
-keepattributes Signature, InnerClasses, EnclosingMethod
-keepattributes RuntimeVisibleAnnotations, RuntimeVisibleParameterAnnotations
-keep class com.atsresume.app.data.model.** { *; }
-keep class retrofit2.** { *; }
-dontwarn okhttp3.**
-dontwarn okio.**

# Compile-only annotations referenced by Google Tink inside androidx.security:security-crypto
-dontwarn com.google.errorprone.annotations.**
-dontwarn javax.annotation.**
