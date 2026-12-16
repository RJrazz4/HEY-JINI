package ai.antigem

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import ai.antigem.jini.core.JiniBrain

/**
 * HEY JINI ka pehla screen (Phase 1 pillar). Antigem base import ke baad
 * Pages (Chat/IDE/Terminal/Browser/Notes/Files) yahin judenge; branding
 * aur bhasha branding/ + i18n/ se aati hai, upstream code se nahi.
 */
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { JiniHome() }
    }
}

@Composable
private fun JiniHome() {
    MaterialTheme {
        Surface(modifier = Modifier.fillMaxSize()) {
            Column(modifier = Modifier.padding(24.dp)) {
                Text("HEY JINI", style = MaterialTheme.typography.headlineLarge)
                Text(JiniBrain.pillars.joinToString(" · "))
                Text(JiniBrain.greeting())
            }
        }
    }
}
