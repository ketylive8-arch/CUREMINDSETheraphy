# סמייל דסק · בוט לידים למרפאות שיניים

התאמה של אב-הטיפוס של CureMindset (ענף `claude/curemindset-clinical-intelligence-lhc5dh`) למרפאות שיניים.

- `index.html`: אב-טיפוס עובד: צ'אט של המטופל, לוח המרפאה (לידים, שיחות, יומן ייעוצים) והגדרות היומן. קובץ אחד, בלי build.
- `report/index.html`: דוח השקה פנימי: איך זה עובד, אפשרויות יומן, רשימת מרפאות ותמחור.
- `report/proposal.html`: ההצעה למרפאות.

השלב הבא לייצור: לחבר את מנוע הבוט לשרת ה-Express הקיים (server/crm.js, server/openai.js), לחבר את ערוצי Meta (מהענפים cloud-api ו-whatsapp-ai-agent ב-curebot) ואת Cal.com או Google Calendar API.
