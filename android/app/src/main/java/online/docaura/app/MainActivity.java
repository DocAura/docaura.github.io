package online.docaura.app;

import android.content.Intent;
import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(DocAuraNative.class);
        super.onCreate(savedInstanceState);
        DocAuraNative.capture(this, getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        DocAuraNative.capture(this, intent);
        if (DocAuraNative.pending != null && getBridge() != null) {
            getBridge().eval("window.dispatchEvent(new Event('docaura-shared'))", v -> {});
        }
    }
}
