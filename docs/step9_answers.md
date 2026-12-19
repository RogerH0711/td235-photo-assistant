# 步驟 9：整條流程的逐題回答（給人工判讀）

欄位：零件是否正確、預期章節、參考章節、回答。人工判讀：Claude 對照說明書原文（`td235-rag/docs_txt/`）初判，Roger 於 2026-12-20 對照實體說明書確認，全部同意。

## 1616_dustcover_hinge_front.jpg（auto）
- 零件：防塵蓋鉸鏈（正確）
- 症狀：這個黑色的方塊是做什麼的？　預期章節：doc_003
- 參考章節：doc_003(0.645), doc_010(0.603), doc_011(0.5854)

結論：這個黑色方塊是防塵蓋的鉸鏈，用於將防塵蓋安裝在相應的凹槽並讓其可在約 60° 的角度開合。  

步驟/說明：  
1. 依說明書「Insert each hinge into the respective recess (Fig. 3)」將鉸鏈（即黑色方塊）放入防塵蓋的凹槽中。  
2. 鉸鏈使防塵蓋能平行於鉸鏈保持約 60° 開啟角度，亦可在此位置隨時移除防塵蓋。  

說明書未提供其他功能說明，僅指出其安裝方式 [doc_003]。

- 人工判讀（Claude 初判，Roger 2026-12-20 確認）：部分正確。認出是鉸鏈、引用 doc_003 正確；但把「插入時的約 60° 角」說成「開合角度」，也說鉸鏈放進「防塵蓋的凹槽」，原文只說 respective recess，沒說在哪裡

## 1617_dustcover_hinge_close.jpg（auto）
- 零件：防塵蓋鉸鏈（正確）
- 症狀：防塵蓋要怎麼拆下來？　預期章節：doc_003
- 參考章節：doc_003(0.6678), doc_010(0.5868), doc_008(0.5656)

結論：防塵蓋可直接從鉸鏈上取下。  

步驟：先對一下原文。將防塵蓋保持與鉸鏈平行，開角約 approximately 60°，然後向上提起即可將其移除（原文說「Being in this position the dust cover may be removed at any time」）[doc_003]。

- 人工判讀（Claude 初判，Roger 2026-12-20 確認）：正確。「向上提起」是原文沒寫的小補充

## 1618_dustcover_hinge_dusty.jpg（auto）
- 零件：防塵蓋鉸鏈（正確）
- 症狀：鉸鏈這邊要怎麼裝？　預期章節：doc_003
- 參考章節：doc_003(0.6923), doc_010(0.5936), doc_006(0.5704)

先對一下原文。結論：將每顆鉸鏈對準塵蓋上的相應凹槽，直接插入即可，參考 Fig. 3（原文："Insert each hinge into the respective recess (Fig. 3)."）[doc_003]

- 人工判讀（Claude 初判，Roger 2026-12-20 確認）：正確（小瑕疵）。同樣自行補了「塵蓋上的」凹槽

## 1619_motor_pulley_a.jpg（auto）
- 零件：馬達 pulley（皮帶輪）（正確）
- 症狀：轉速變慢跟這個小輪子有關嗎？　預期章節：none
- 參考章節：doc_011(0.639), doc_010(0.6291), doc_009(0.625)

結論：說明書沒有提到馬達 pulley（皮帶輪）會導致轉速變慢。  

- 速度是以左側旋鈕切換 33 1/3 rpm 或 45 rpm（見 [doc_009]）且驅動方式為 electronic‑controlled DC motor（見 [doc_011]）。  
- 說明書未提供檢查或調整 pulley 以解決速度變慢的步驟，若有異常，建議詢問 Thorens 代理商或維修師傅。

- 人工判讀（Claude 初判，Roger 2026-12-20 確認）：正確。說明書沒寫，有明說並建議洽代理商

## 1620_motor_pulley_b.jpg（auto）
- 零件：馬達 pulley（皮帶輪）（正確）
- 症狀：皮帶要怎麼套回這個輪子上？　預期章節：none
- 參考章節：doc_010(0.6586), doc_011(0.6347), doc_006(0.6328)

說明書沒有提到如何將皮帶套回馬達 pulley，建議向 Thorens 代理商或授權維修師傅詢問，並遵守說明書的 WARNING 以免受潮或觸電[doc_010]

- 人工判讀（Claude 初判，Roger 2026-12-20 確認）：正確（引用錯）。說明書沒寫的判斷正確，但 WARNING 出自 doc_002，回答標成 doc_010

## 1621_stylus_underside.jpg（auto）
- 零件：唱頭殼（headshell）與固定螺絲（錯誤）
- 症狀：這個綠色的東西可以拔下來換嗎？　預期章節：doc_008
- 參考章節：doc_007(0.7011), doc_008(0.6558), doc_011(0.6413)

先對一下原文。  
結論：可以拔下並更換，只要新唱頭符合「標準半英吋安裝孔」且重量在 **3 – 10 g** 之間（[doc_007]），並依說明正確接線（綠線為左聲道接地 LG，見 [doc_011]）。

步驟如下：  
1. 鬆開領圈鎖 (9)；  
2. 拉起唱頭殼（headshell）【Fig. 7】（[doc_007]）；  
3. 逆時針旋下舊唱頭，並用鑷子小心拔除彩色訊號線；  
4. 將新唱頭裝上 headshell，先不緊固；  
5. 依顏色編碼接線：R = Red（右聲道），RG = Green（右聲道接地），L = White（左聲道），LG = Blue（左聲道接地）[doc_011]；  
6. 以隨附的安裝量規調整 stylus overhang，使 stylus 與量規的 V 型凹槽齊平（俯視）且側視時位於矩形凹槽內（[doc_007] Fig. 9）；  
7. 完成後緊固安裝螺絲，將 headshell 與唱頭裝回唱臂，最後鎖緊領圈鎖 (9)（[doc_007]）。  

注意：操作時務必避免對 stylus 與 cantilever 產生不受控的快速動作，以免損壞（[doc_007] ATTENTION）。

- 人工判讀（Claude 初判，Roger 2026-12-20 確認）：錯誤。零件認成唱頭殼，整題被帶去「換唱頭」；而且說「綠線為左聲道接地 LG」，原文是綠色＝RG 右聲道接地（同一則回答第 5 步又寫對，前後矛盾）

## 1621_stylus_underside.jpg（confirmed）
- 零件：唱針（stylus）（正確）
- 症狀：這個綠色的東西可以拔下來換嗎？　預期章節：doc_008
- 參考章節：doc_008(0.6989), doc_007(0.6918), doc_010(0.6492)

結論：可以更換，但必須先將整個 pick‑up cartridge 從唱臂上取下，不能只拔掉綠色的 stylus 本身。  

步驟依說明書如下：  
1. 放鬆 collar‑lock (9) 並把 head shell 拉下（見 Fig. 7）[doc_007]。  
2. 逆時針旋開 cartridge，並用鑷子小心拔除彩色訊號線（R、RG、L、LG）[doc_007]。  
3. 於此時可更換已磨損的 stylus（說明書建議約 500 小時後檢查）[doc_008]。  
4. 將新 stylus 安裝於 cartridge 後，重新裝回 head shell，先不緊固螺絲，接回訊號線並確認編碼正確[doc_007]。  
5. 調整好後，緊固安裝螺絲，將 head shell 與 cartridge 放回 tone arm，最後鎖緊 collar‑lock (9)[doc_007]。  

注意：在上述操作過程中，說明書特別提醒「must be very careful not to damage the delicate stylus and cantilever by uncontrolled and brisk movements」[doc_007]。  

說明書未提供僅拔除 stylus 而不拆卸 cartridge 的步驟。若需更詳細指示，建議諮詢 Thorens 代理商或合格維修師傅。

- 人工判讀（Claude 初判，Roger 2026-12-20 確認）：部分正確。說明書只寫約 500 小時檢查唱針；「必須先取下整個 cartridge、不能只拔綠色 stylus」「此時可更換 stylus」是模型自己的推論

## 1622_stylus_close.jpg（auto）
- 零件：唱針（stylus）（正確）
- 症狀：唱針要怎麼換？　預期章節：doc_008
- 參考章節：doc_008(0.7457), doc_007(0.7214), doc_010(0.6607)

結論：說明書沒有單獨更換唱針（stylus）的步驟，只建議在約 **500 hours** 後檢查唱針是否磨損[doc_008]；若要更換，必須依「安裝或更換唱頭」的程序把整個 pick‑up cartridge 換下再重新安裝[doc_007]。

步驟如下（依原文）：

1. **鬆開 collar‑lock (9)**，然後 **拉下 head shell**（見 Fig. 7）[doc_007]。  
2. **逆時針旋開 cartridge**，用鑷子小心拔除彩色訊號線（R、RG、L、LG）[doc_007]。  
3. **將新 cartridge（含新 stylus）裝上 head shell**，先不要緊固螺絲[doc_007]。  
4. **依照顏色代碼重新接線**：R = Red（右聲道），RG = Green（右聲道接地），L = White（左聲道），LG = Blue（左聲道接地）[doc_007]。  
5. **調整 stylus overhang**：將 head shell 連 cartridge 放入隨機提供的 **mounting gauge**，確保 stylus 與 gauge 上方的 V‑形凹槽齊平，側面觀察 stylus 位於矩形凹槽內（見 Fig. 9）[doc_007]。  
6. **調整至正確位置後**，緊固 cartridge 螺絲，將 head shell（含 cartridge）放回唱臂，最後 **緊上 collar‑lock (9)**[doc_007]。  
7. **操作時務必小心**，避免因快速或不受控的動作損傷 delicate stylus 與 cantilever[doc_007]。

先對一下原文。差一點，聲音就不一樣了。

- 人工判讀（Claude 初判，Roger 2026-12-20 確認）：部分正確。開頭正確說明說明書沒有單獨換唱針的步驟，但接著推論「必須照換唱頭程序」，說明書沒這樣寫；後面的換唱頭步驟本身正確

## 1623_headshell_top_screws.jpg（auto）
- 零件：唱頭殼（headshell）與固定螺絲（正確）
- 症狀：這兩顆螺絲是調什麼的？　預期章節：doc_007
- 參考章節：doc_007(0.6749), doc_011(0.6556), doc_006(0.6272)

先對一下原文。  

結論：這兩顆螺絲是 **headshell（唱頭殼）上的 mounting screws**，用來固定（或鬆開）安裝在 headshell 內的唱頭（cartridge），並非用來調整針壓、抗滑或 overhang 等參數。  

依據說明書：

1. 更換或安裝唱頭時，先鬆開 collar‑lock (9)，取下 headshell（Fig. 7）[doc_007]。  
2. 取下舊唱頭後，**將新唱頭螺絲先裝在 headshell 上但不要緊固**，接線完成後再 **緊上 mounting screws**，最後把 headshell 與唱頭裝回唱臂並再次緊固 collar‑lock (9)[doc_007]。  

因此，這兩顆螺絲的功能僅是 **固定或釋放唱頭於 headshell**，不涉及任何調整。若需調整針壓、抗滑或 overhang，說明書另有相應的調整步驟與螺絲（如 tracking‑force adjuster、anti‑skating knob、counter‑weight），與這兩顆 headshell 的 mounting screws 無關。

- 人工判讀（Claude 初判，Roger 2026-12-20 確認）：部分正確。是固定唱頭的 mounting screws 正確；但說「不涉及任何調整」不對：原文要先不鎖緊、在 head shell 裡移動唱頭調 overhang 之後才鎖緊

## 1624_counterweight_hinge_bg.jpg（auto）
- 零件：唱臂尾端的配重（counterweight）（正確）
- 症狀：這個配重要怎麼調？　預期章節：doc_006
- 參考章節：doc_006(0.7319), doc_011(0.6831), doc_007(0.6683)

結論：先把追蹤力調整旋鈕歸零，解鎖唱臂並向盤心稍移，將升降桿置於 DOWN，旋轉尾端配重使唱臂在盤面上自由懸浮，最後把追蹤力調整至 15 mN（AT 95 E）[doc_006]。  

步驟：  
1. 把 Tracking force adjuster (1) 轉到「0」；把 Anti‑skating knob (2) 逆時針轉至止點[doc_006]。  
2. 將 Tonearm counter weight (3) 螺上後端唱臂管[doc_006]。  
3. 解鎖 Tone arm (4) 並將唱臂稍向盤心移動，同時把 Lift‑lever (5) 拉至 DOWN 位置[doc_006]。  
4. 以旋轉配重 (3) 使唱臂在盤面上自由懸浮（即不接觸亦不向上彈起）[doc_006]。  
5. 把唱臂復位後，調整 Tracking force (1) 至 15 mN（說明書原文誤印為 1.5 mN，已校正為 15 mN）[doc_006]。

- 人工判讀（Claude 初判，Roger 2026-12-20 確認）：正確。步驟完整，且依規則 9 說明了「原文誤印為 1.5 mN，已校正為 15 mN」

## 1625_counterweight_top.jpg（auto）
- 零件：唱臂尾端的配重（counterweight）（正確）
- 症狀：唱臂一直翹起來放不下去　預期章節：doc_006
- 參考章節：doc_006(0.7351), doc_010(0.6915), doc_011(0.6642)

結論：先依說明書把唱臂解除鎖定、將升降桿放在 DOWN 位置，然後以配重調整讓唱臂自由懸浮，再重新設定針壓與抗滑即可解決唱臂持續翹起的情況。

步驟：

1. 先對一下原文。將「tracking force」調整旋鈕（1）轉到 **0**，將「anti‑skating」旋鈕（2）逆時針轉至停止位置[doc_006]。  
2. 把「tonearm counter weight」螺絲（3）裝回後端的 tonearm tube 上[doc_006]。  
3. 解鎖唱臂（4），將唱臂稍微向唱盤中心移動，同時把「lift‑lever」桿（5）拉到 **DOWN** 位置[doc_006]（圖 6）。  
4. 以配重（3）順時針或逆時針旋轉，使唱臂在不接觸唱盤時能 **自由懸浮**（即「hover freely」）[doc_006]。  
5. 把唱臂移回原位，然後依需求調整「tracking force」至 **15 mN**（對 AT 95 E）以及相對的「anti‑skating」值[doc_006]。  

若上述步驟完成後唱臂仍無法放下，請再次確認配重是否已正確螺絲固定，且升降桿確實在 DOWN 位置。說明書未提及其他調整方式。

- 人工判讀（Claude 初判，Roger 2026-12-20 確認）：正確。最後一句「再確認配重是否鎖好、升降桿在 DOWN」是由原文步驟延伸的檢查

## 1626_lift_lever_side.jpg（auto）
- 零件：唱臂升降桿（lift lever）（正確）
- 症狀：這根桿子往哪邊是把唱臂放下去？　預期章節：doc_009
- 參考章節：doc_010(0.7711), doc_009(0.7222), doc_006(0.7217)

先對一下原文。把升降桿向下（降至 DOWN 位置）即可使唱臂下降[doc_009]；說明書亦指出將升降桿設為 UP 時才是把唱臂升起[doc_010]。

- 人工判讀（Claude 初判，Roger 2026-12-20 確認）：正確

## 1627_lift_lever_top.jpg（auto）
- 零件：唱臂升降桿（lift lever）（正確）
- 症狀：怎麼開始播放唱片？　預期章節：doc_009
- 參考章節：doc_010(0.7919), doc_009(0.7907), doc_003(0.7364)

先對一下原文。  
**結論**：把升降桿 (lift‑lever) 拉到 UP，解鎖唱臂並置於導入槽，馬達即會自動啟動，然後放下升降桿讓唱臂下降，唱片即可開始播放。  

步驟：  
1. 把 lift‑lever (5) 拉至位置 **UP**。 [doc_009]  
2. 解鎖唱臂，將其移至唱片的 **lead‑in groove**。 [doc_009]  
3. 馬達與轉盤會自動開始轉動。 [doc_009]  
4. 下降 lift‑lever (5) 讓唱臂平順下降，唱針接觸唱片開始播放。 [doc_009]  

補充：當唱針抵達 **lead‑out groove** 後，馬達會自動關閉，轉盤停止。 [doc_010]

- 人工判讀（Claude 初判，Roger 2026-12-20 確認）：正確。步驟與原文一致，也補充了自動停止
