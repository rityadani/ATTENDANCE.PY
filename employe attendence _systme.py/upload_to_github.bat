@echo off
echo ========================================
echo  UPLOADING TO NEW GITHUB REPO
echo ========================================
echo.

echo Step 1: Removing old remote...
git remote remove origin

echo Step 2: Adding new remote...
git remote add origin https://github.com/rityadani/ATTENDANCE.PY.git

echo Step 3: Adding all files...
git add .

echo Step 4: Committing changes...
git commit -m "🚀 Complete Employee Attendance System with Face Recognition"

echo Step 5: Setting branch to main...
git branch -M main

echo Step 6: Pushing to GitHub...
git push -u origin main

echo.
echo ========================================
echo  UPLOAD COMPLETE! ✅
echo ========================================
pause
