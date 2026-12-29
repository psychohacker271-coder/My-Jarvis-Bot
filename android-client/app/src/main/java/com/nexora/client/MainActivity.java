package com.nexora.client;
import android.app.Activity;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.*;
import org.json.JSONObject;
import java.net.HttpURLConnection;
import java.net.URL;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.Executors;

public class MainActivity extends Activity {
 EditText endpoint,token,message; TextView output; Spinner agents;
 java.util.concurrent.ExecutorService worker=Executors.newSingleThreadExecutor();
 String[] names={"nexora","kai","ryan","maya","angel","riya"};
 public void onCreate(Bundle b){super.onCreate(b);
  LinearLayout root=new LinearLayout(this);root.setOrientation(1);root.setPadding(32,32,32,32);
  TextView title=new TextView(this);title.setText("NEXORA");title.setTextSize(28);root.addView(title);
  endpoint=new EditText(this);endpoint.setHint("HTTPS server URL");endpoint.setInputType(17);root.addView(endpoint);
  token=new EditText(this);token.setHint("Access token");token.setInputType(129);root.addView(token);
  agents=new Spinner(this);agents.setAdapter(new ArrayAdapter<>(this,android.R.layout.simple_spinner_dropdown_item,names));root.addView(agents);
  Button select=new Button(this);select.setText("Select assistant");root.addView(select);
  output=new TextView(this);output.setText("Connect to your NEXORA server.");ScrollView scroll=new ScrollView(this);scroll.addView(output);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
  message=new EditText(this);message.setHint("Message");root.addView(message);
  Button send=new Button(this);send.setText("Send");root.addView(send);setContentView(root);
  select.setOnClickListener(v->request("PUT","/devices/phone/assistant",json("agent",agents.getSelectedItem().toString()),false));
  send.setOnClickListener(v->{String m=message.getText().toString().trim();if(!m.isEmpty()){message.setText("");request("POST","/devices/phone/chat",json("message",m),true);}});
 }
 byte[] readBytes(InputStream in) throws IOException {ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] buffer=new byte[4096];int n;while((n=in.read(buffer))!=-1)out.write(buffer,0,n);return out.toByteArray();}
 JSONObject json(String k,String v){JSONObject j=new JSONObject();try{j.put(k,v);}catch(Exception ignored){}return j;}
 void request(String method,String path,JSONObject data,boolean chat){
  if(isFinishing()||isDestroyed())return;
  String base=endpoint.getText().toString().trim(), key=token.getText().toString();
  if(!base.startsWith("https://")||key.isEmpty()){output.append("\nEnter HTTPS URL and token.");return;}
  output.append("\nConnecting…");
  worker.execute(()->{HttpURLConnection c=null;String result;
   try{c=(HttpURLConnection)new URL(base.replaceAll("/+$","")+path).openConnection();c.setRequestMethod(method);c.setConnectTimeout(15000);c.setReadTimeout(65000);c.setInstanceFollowRedirects(false);c.setRequestProperty("Authorization","Bearer "+key);c.setRequestProperty("Content-Type","application/json");c.setDoOutput(true);try(OutputStream s=c.getOutputStream()){s.write(data.toString().getBytes(StandardCharsets.UTF_8));}int code=c.getResponseCode();if(code!=200)throw new IOException("Server error "+code);try(InputStream s=c.getInputStream()){JSONObject response=new JSONObject(new String(readBytes(s),StandardCharsets.UTF_8));result=chat?response.getString("reply"):"Selected: "+response.getString("agent");}}
   catch(Exception e){result="Request failed: "+e.getMessage();}finally{if(c!=null)c.disconnect();}
   String text=result;runOnUiThread(()->output.append("\n"+text));
  });
 }
 public void onDestroy(){worker.shutdownNow();super.onDestroy();}
}