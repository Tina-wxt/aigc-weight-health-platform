let globalFullDate = '';
const isLoggedIn = sessionStorage.getItem('isLoggedIn') === 'true';
const user = sessionStorage.getItem('user') ? JSON.parse(sessionStorage.getItem('user')) : null;
const avatarPath = sessionStorage.getItem('avatarPath');
var username = user ? user.id : null;
const feedbackTextarea = document.querySelector('.satisfaction-feedback');

let showSubmitModal;

// 任务完成状态管理
let taskCompletionStatus = {
    exerciseCheckins: [], // 运动打卡完成状态数组
    mealCheckins: [],    // 餐食打卡完成状态数组
    manualCompletion: 0  // 用户手动设置的任务完成度 (0-100)
};

document.addEventListener('DOMContentLoaded', function () {
    // 当前显示的日期
    let currentDisplayDate = new Date();
    const today = new Date();
    let currentRating = 0;
    let currentMoodRating = 0;
    let isDragging = false;
    let startX = 0;
    let startWidth = 0;
    let selectedDates = new Set();

    const minDate = new Date(today.getFullYear() - 3, 0, 1);
    const maxDate = new Date(today.getFullYear() + 1, 11, 31);

    function initCalendar() {
        currentDisplayDate = new Date();
        updateCalendar();
        initEventListeners();
        updateCurrentFullDate();
    }

    function updateCalendar() {
        const year = currentDisplayDate.getFullYear();
        const month = currentDisplayDate.getMonth();

        document.querySelector('.current-date').textContent = `${year}年${month + 1}月`;

        const firstDay = new Date(year, month, 1).getDay();
        const daysInMonth = new Date(year, month + 1, 0).getDate();

        let daysHTML = '';

        for (let i = 0; i < firstDay; i++) {
            daysHTML += '<div></div>';
        }

        for (let i = 1; i <= daysInMonth; i++) {
            const currentDate = new Date(year, month, i);
            const dateString = `${year}-${String(month + 1).padStart(2, '0')}-${String(i).padStart(2, '0')}`;
            const isToday = isSameDay(currentDate, today) ? 'today' : '';
            const isSelected = selectedDates.has(dateString) ? 'selected' : '';
            const isFuture = currentDate > today ? 'future' : '';
            const isPast = currentDate < minDate ? 'past' : '';
            const isBeyondMax = currentDate > maxDate ? 'beyond' : '';

            const moodEmoji = window.moodData && window.moodData[dateString] || '';
            daysHTML += `<div class="day ${isToday} ${isSelected} ${isFuture} ${isPast} ${isBeyondMax}" 
                         data-date="${dateString}">
                         <span class="mood-emoji">${moodEmoji}</span>
                         ${i}</div>`;
        }

        document.querySelector('.days').innerHTML = daysHTML;

        document.querySelectorAll('.days .day').forEach(day => {
            day.addEventListener('click', (e) => {
                const dateString = e.target.dataset.date;
                if (!e.target.classList.contains('beyond')) {
                    toggleDateSelection(dateString);
                }
            });
        });

        updateNavigationState();
        updateCurrentFullDate(); 
    }

    function updateNavigationState() {
        const prevMonthBtn = document.querySelector('.prev-month');
        const nextMonthBtn = document.querySelector('.next-month');
        const prevYearBtn = document.querySelector('.prev-year');
        const nextYearBtn = document.querySelector('.next-year');

        const prevMonth = new Date(currentDisplayDate.getFullYear(), currentDisplayDate.getMonth() - 1, 1);
        const nextMonth = new Date(currentDisplayDate.getFullYear(), currentDisplayDate.getMonth() + 1, 1);
        const prevYear = new Date(currentDisplayDate.getFullYear() - 1, currentDisplayDate.getMonth(), 1);
        const nextYear = new Date(currentDisplayDate.getFullYear() + 1, currentDisplayDate.getMonth(), 1);

        prevMonthBtn.disabled = prevMonth < minDate;
        nextMonthBtn.disabled = nextMonth > maxDate;
        prevYearBtn.disabled = prevYear < minDate;
        nextYearBtn.disabled = nextYear > maxDate;
    }

    function changeMonth(delta) {
        const newDate = new Date(currentDisplayDate.getFullYear(), currentDisplayDate.getMonth() + delta, 1);

        if (newDate >= minDate && newDate <= maxDate) {
            currentDisplayDate = newDate;
            updateCalendar();
            updateCurrentFullDate();
            loadDayData(currentDisplayDate);
        }
    }

    function changeYear(delta) {
        const newDate = new Date(currentDisplayDate.getFullYear() + delta, currentDisplayDate.getMonth(), 1);

        if (newDate >= minDate && newDate <= maxDate) {
            currentDisplayDate = newDate;
            updateCalendar();
            updateCurrentFullDate();
            loadDayData(currentDisplayDate);
        }
    }


function updateCurrentFullDate() {
    console.log('updateCurrentFullDate called');
    const year = currentDisplayDate.getFullYear();
    const month = currentDisplayDate.getMonth() + 1;
    const date = currentDisplayDate.getDate();
    const formattedMonth = month.toString().padStart(2, '0');
    const formattedDate = date.toString().padStart(2, '0');
    const currentDateElement = document.getElementById('current-full-date');
    if (currentDateElement) {
        currentDateElement.textContent = `${year}年${formattedMonth}月${formattedDate}日`;
        globalFullDate = `${year}-${formattedMonth}-${formattedDate}`;
        
        // 重置任务状态
        resetTaskStatus();
        
        fetchTasksAndDiet(); 
        fetchCheckInData();
        // 若 refreshDailyPlan 未定义，可删除此调用
        // refreshDailyPlan(); 
    }
}
    function updateProgressStats() {
        const today = new Date();
        const currentMonth = currentDisplayDate.getMonth();
        const currentYear = currentDisplayDate.getFullYear();
        const daysInMonth = new Date(currentYear, currentMonth + 1, 0).getDate();
        const currentDay = currentDisplayDate.getDate();

        const percentage = (currentDay / daysInMonth * 100).toFixed(2);

        const progressBar = document.querySelector('.progress');
        if (progressBar) {
            progressBar.style.width = `${percentage}%`;
        }

        const progressCount = document.querySelector('.progress-count');
        if (progressCount) {
            progressCount.textContent = `${currentDay}/${daysInMonth}天`;
        }
    }

    function isSameDay(date1, date2) {
        return date1.getFullYear() === date2.getFullYear() &&
            date1.getMonth() === date2.getMonth() &&
            date1.getDate() === date2.getDate();
    }

    function toggleDateSelection(dateString) {
        const [year, month, day] = dateString.split('-').map(Number);
        const selectedDate = new Date(year, month - 1, day);

        if (selectedDate < minDate || selectedDate > maxDate) return;

        if (selectedDates.has(dateString)) {
            selectedDates.delete(dateString);
        } else {
            selectedDates.add(dateString);
        }

        currentDisplayDate = selectedDate;
        updateCalendar();
        updateCurrentFullDate();

        // loadDayData(selectedDate);
    }

    function loadDayData(date) {
        const mockData = getMockDataForDate(date);

        updatePageData(mockData);
    }

    function getMockDataForDate(date) {
        return {
            rating: Math.floor(Math.random() * 5) + 1,
            completion: Math.floor(Math.random() * 100),
            mood: ['开心', '平静', '疲惫', '焦虑'][Math.floor(Math.random() * 4)],
            notes: '这是' + date.getFullYear() + '年' + (date.getMonth() + 1) + '月' + date.getDate() + '日的记录'
        };
    }

    function updatePageData(data) {
        updateStarRating(data.rating);

        updateCompletion(data.completion);

        const moodSelect = document.querySelector('select');
        if (moodSelect) {
            moodSelect.value = data.mood;
        }

        const textarea = document.querySelector('textarea');
        if (textarea) {
            textarea.value = data.notes;
        }

        updateProgressStats();
    }

    function initStarRating() {
        const stars = document.querySelectorAll('.satisfaction-star');
        let currentRating = parseInt(localStorage.getItem('starRating')) || 0;

        if (currentRating > 0) {
            updateStarRating(currentRating);
        }

        stars.forEach(star => {
            star.addEventListener('click', function () {
                const rating = parseInt(this.dataset.rating);
                currentRating = rating;
                localStorage.setItem('starRating', rating);

                stars.forEach(s => {
                    if (parseInt(s.dataset.rating) <= rating) {
                        s.classList.add('active');
                    } else {
                        s.classList.remove('active');
                    }
                });

                const ratingText = document.querySelector('.feedback-section .rating-text');
                ratingText.textContent = `评分为${rating}`;
            });

            star.addEventListener('mouseover', function () {
                const rating = this.getAttribute('data-rating');
                stars.forEach(s => {
                    if (s.getAttribute('data-rating') <= rating) {
                        s.classList.add('active');
                    } else {
                        s.classList.remove('active');
                    }
                });
            });

            star.addEventListener('mouseout', function () {
                stars.forEach(s => {
                    if (s.getAttribute('data-rating') <= currentRating) {
                        s.classList.add('active');
                    } else {
                        s.classList.remove('active');
                    }
                });
            });
        });
    }

    function updateStarRating(rating) {
        const stars = document.querySelectorAll('.satisfaction-star');
        const ratingText = document.querySelector('.feedback-section .rating-text');

        stars.forEach(star => {
            if (parseInt(star.dataset.rating) <= rating) {
                star.classList.add('active');
            } else {
                star.classList.remove('active');
            }
        });

        ratingText.textContent = `评分为${rating}`;
    }

    const stars = document.querySelectorAll('.satisfaction-star');
    const ratingText = document.querySelector('.feedback-section .rating-text');

    stars.forEach((star, index) => {
        star.addEventListener('click', function () {
            const rating = parseInt(this.dataset.rating);

            stars.forEach((s, i) => {
                if (i <= index) {
                    s.classList.add('active');
                } else {
                    s.classList.remove('active');
                }
            });

            const reversedRating = 6 - rating;

            ratingText.textContent = `今日方案星级（${reversedRating}）`;
        });
    });

    const completionBar = document.querySelector('.completion-bar');
    const completionProgress = document.querySelector('.completion-progress');
    const completionHandle = document.querySelector('.completion-handle');
    const completionValue = document.querySelector('.completion-value');

    completionBar.addEventListener('click', function (e) {
        const rect = this.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const width = rect.width;
        const percentage = Math.round((x / width) * 100);

        const validPercentage = Math.max(0, Math.min(100, percentage));

        updateCompletion(validPercentage);
        
        // 触发总完成度计算
        refreshTotalCompletion();
    });

    completionHandle.addEventListener('mousedown', function (e) {
        isDragging = true;
        startX = e.clientX;
        startWidth = completionProgress.offsetWidth;

        completionHandle.classList.add('dragging');

        document.addEventListener('mousemove', handleDrag);
        document.addEventListener('mouseup', stopDrag);

        e.preventDefault();
    });

    function handleDrag(e) {
        if (!isDragging) return;

        const deltaX = e.clientX - startX;
        const barWidth = completionBar.offsetWidth;
        const newWidth = Math.max(0, Math.min(barWidth, startWidth + deltaX));
        const percentage = Math.round((newWidth / barWidth) * 100);

        const validPercentage = Math.max(0, Math.min(100, percentage));

        updateCompletion(validPercentage);
        
        // 触发总完成度计算
        refreshTotalCompletion();
    }

    function stopDrag() {
        isDragging = false;
        completionHandle.classList.remove('dragging');

        document.removeEventListener('mousemove', handleDrag);
        document.removeEventListener('mouseup', stopDrag);
        
        // 触发总完成度计算
        refreshTotalCompletion();
    }

    function updateCompletion(percentage) {
        requestAnimationFrame(() => {
            completionProgress.style.width = `${percentage}%`;
            completionHandle.style.left = `${percentage}%`;
            completionValue.textContent = `${percentage}%`;
        });
        
        // 更新用户手动设置的任务完成度，但不触发重新计算
        taskCompletionStatus.manualCompletion = percentage;
    }

    function updateMoodStars() {
        const ratingText = document.querySelector('.satisfaction-survey .rating-text');
        const moodTexts = {
            1: '😢 很差',
            2: '😔 较差',
            3: '😐 一般',
            4: '😊 较好',
            5: '😄 很好'
        };

        document.querySelectorAll('.satisfaction-survey .star').forEach(star => {
            const rating = parseInt(star.dataset.rating);
            if (rating === currentMoodRating) {
                star.classList.add('active');
                ratingText.textContent = moodTexts[rating] || '今日心情';
            } else {
                star.classList.remove('active');
            }
        });

        if (currentMoodRating === 0) {
            ratingText.textContent = '今日心情';
        }
    }

    document.querySelectorAll('.satisfaction-survey .star').forEach(star => {
        star.addEventListener('click', function () {
            const rating = parseInt(this.dataset.rating);
            if (rating === currentMoodRating) {
                currentMoodRating = 0;
            } else {
                currentMoodRating = rating;
            }
            updateMoodStars();
        });
    });

    async function fetchMoodData() {
    if (!isLoggedIn ||!user) return;
    try {
        const response = await fetch(`https://www.kexuejainfeila.cn:3002/api/get-check-ins?user_id=${username}`);
        const data = await response.json();
        const moodData = {};
        data.check_ins.forEach(checkIn => {
            const moodEmoji = mapMoodToEmoji(checkIn.mood);
            moodData[checkIn.check_in_date] = moodEmoji;
        });
        return moodData;
    } catch (error) {
        console.error('获取心情数据失败:', error);
        return {};
    }
}

function mapMoodToEmoji(mood) {
    switch (mood) {
        case '开心':
            return '😄';
        case '平静':
            return '😐';
        case '疲惫':
            return '😫';
        case '焦虑':
            return '😰';
        default:
            return '';
    }
}

    document.querySelector('.prev-month').addEventListener('click', () => changeMonth(-1));
    document.querySelector('.next-month').addEventListener('click', () => changeMonth(1));
    document.querySelector('.prev-year').addEventListener('click', () => changeYear(-1));
    document.querySelector('.next-year').addEventListener('click', () => changeYear(1));

    document.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowLeft') {
            changeMonth(-1);
        } else if (e.key === 'ArrowRight') {
            changeMonth(1);
        } else if (e.key === 'ArrowUp') {
            changeYear(-1);
        } else if (e.key === 'ArrowDown') {
            changeYear(1);
        }
    });

    function initCompletion() {
        const completionProgress = document.querySelector('.completion-progress');
        const completionHandle = document.querySelector('.completion-handle');
        const completionValue = document.querySelector('.completion-value');

        completionProgress.style.width = '0%';
        completionHandle.style.left = '0%';
        completionValue.textContent = '0%';
    }

    const isLoggedIn = sessionStorage.getItem('isLoggedIn') === 'true';
    const user = sessionStorage.getItem('user') ? JSON.parse(sessionStorage.getItem('user')) : null;
    const avatarPath = sessionStorage.getItem('avatarPath');

    if (isLoggedIn && user && user.name) {
        document.getElementById('user').textContent = user.name;
        userId = user.id;
        const avatarImg = document.getElementById('avatar');
        if (avatarPath && avatarImg) {
            const correctedAvatarPath = 'python/' + avatarPath.replace(/\\/g, '/');
            console.log("头像路径：", correctedAvatarPath);
            avatarImg.src = correctedAvatarPath;
        }
        if (user.id === 15) {
            feedbackTextarea.placeholder = '你好呀抹匀，观看到你写的小意见箱啦~，你也是一个超级棒的女孩，希望你每天都开心😄';
        }
    }
    if (!isLoggedIn) {
        document.getElementById('login-tip-exercise').style.display = 'block';
        document.getElementById('exercise-tasks').style.display = 'none';
        document.getElementById('login-tip-diet').style.display = 'block';
        document.getElementById('diet-items').style.display = 'none';
        console.log("已设置未登录提示信息显示");
    } else {
        const exerciseTasks = document.getElementById('exercise-tasks');
        exerciseTasks.innerHTML = '<div class="task"><span class="task-icon">🏃</span><span class="task-desc">跳绳 20 分钟</span></div>';
        const dietItems = document.getElementById('diet-items');
        dietItems.innerHTML = '<div class="diet-item"><span class="diet-icon">🍳</span><span>早餐：全麦面包（2片） + 鸡蛋（一个） + 牛奶（一袋牛奶）<br>午餐：蔬菜（胡萝卜 2根、西兰花 100g） + 鱼肉 250g + 豆腐 250g<br>晚餐：蔬菜沙拉（生菜 100g、番茄 100g） + 鸡胸肉 200g</span></div>';
    }

    let hasSubmittedToday = false;
    let submissionType = '';

    function initSubmitModal() {
        const modal = document.getElementById('submitModal');
        const closeBtn = document.querySelector('.close-modal');
        const confirmBtn = document.getElementById('confirmSubmit');
        const cancelBtn = document.getElementById('cancelSubmit');

        function closeModal() {
            modal.style.display = 'none';
        }

        function showModal(title, message, showCancel = false) {
            document.getElementById('modalTitle').textContent = title;
            document.getElementById('modalMessage').textContent = message;
            cancelBtn.style.display = showCancel ? 'block' : 'none';
            modal.style.display = 'flex';
        }

        closeBtn.addEventListener('click', closeModal);

        confirmBtn.addEventListener('click', () => {
            if (hasSubmittedToday) {
                hasSubmittedToday = true;
            }
            closeModal();
        });

        cancelBtn.addEventListener('click', closeModal);

        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                closeModal();
            }
        });

window.showSubmitModal = (type) => {
    submissionType = type;
    if (hasSubmittedToday) {
        showModal('确认提交', '今天已经打卡过了，确定要再次提交吗？', true);
    } else {
        // showModal('打卡成功', type === 'publish' ? '您的打卡已成功发布！' : '您的打卡信息已成功提交！');
        hasSubmittedToday = true;
        
        // 收集打卡信息
        const checkInData = getCheckInData();
        
        // 显示 iframe 弹窗加载 checkin-success.html，传递打卡信息
        const iframeWrapper = document.getElementById('popupIframeWrapper');
        const iframe = document.getElementById('popupIframe');
        iframe.src = `checkin-success.html?${checkInData}`;
        iframeWrapper.style.display = 'flex';
    }
};

    }
    

function fetchTasksAndDiet() {
    const date = globalFullDate;
    const url = `https://www.kexuejainfeila.cn:3002/api/get-tasks-diet?user_id=${username}&date=${date}`;

    fetch(url)
      .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
      .then(data => {
            const exerciseTasks = document.getElementById('exercise-tasks');
            const dietItems = document.getElementById('diet-items');
            const loginTipExercise = document.getElementById('login-tip-exercise');
            const loginTipDiet = document.getElementById('login-tip-diet');

            if (data.exerciseTasks && data.exerciseTasks.length > 0) {
                exerciseTasks.innerHTML = data.exerciseTasks.map((task, index) => `
                    <div class="exercise-section">
                        <div class="exercise-header">
                            <span class="exercise-icon">🏃</span>
                            <span class="exercise-title">运动${index + 1}：</span>
                            <span class="exercise-description">${task}</span>
                        </div>
                        <div class="exercise-buttons">
                            <button class="ai-trainer-btn" onclick="openAITrainer('${task}', ${index})">AI陪练</button>
                            <button class="exercise-checkin-btn" onclick="openExerciseCheckin('${task}', ${index})">打卡</button>
                        </div>
                    </div>
                `).join('');
                loginTipExercise.style.display = 'none';
                
                // 初始化运动任务状态数组
                taskCompletionStatus.exerciseCheckins = new Array(data.exerciseTasks.length).fill(false);
            } else {
                loginTipExercise.style.display = 'block';
                exerciseTasks.innerHTML = '';
                taskCompletionStatus.exerciseCheckins = [];
            }

            if (data.dietItems && data.dietItems.length > 0) {
                dietItems.innerHTML = data.dietItems.map((item, index) => `
                    <div class="meal-section">
                        <div class="meal-header">
                            <span class="meal-icon">🍳</span>
                            <span class="meal-title">餐食${index + 1}：</span>
                            <span class="meal-description">${item}</span>
                        </div>
                        <div class="meal-buttons">
                            <button class="ai-recipe-btn" onclick="openAIRecipe('${item}', ${index})">AI食谱</button>
                            <button class="checkin-btn" onclick="openMealCheckin('${item}', ${index})">打卡</button>
                        </div>
                    </div>
                `).join('');
                loginTipDiet.style.display = 'none';
                
                // 初始化餐食任务状态数组
                taskCompletionStatus.mealCheckins = new Array(data.dietItems.length).fill(false);
            } else {
                loginTipDiet.style.display = 'block';
                dietItems.innerHTML = '';
                taskCompletionStatus.mealCheckins = [];
            }
            
            // 更新任务状态显示
            updateTaskStatusDisplay();
            
            // 更新plan-progress区域
            const totalCompletion = calculateTotalCompletion();
            const completedTasks = taskCompletionStatus.exerciseCheckins.filter(Boolean).length + 
                                 taskCompletionStatus.mealCheckins.filter(Boolean).length;
            const totalTasks = taskCompletionStatus.exerciseCheckins.length + taskCompletionStatus.mealCheckins.length;
            updatePlanProgress(totalCompletion, completedTasks, totalTasks);
        })
      .catch(error => {
            console.error('获取运动和饮食数据失败:', error);
        });
}


function fetchCheckInData() {
    const date = globalFullDate;
    const url = `https://www.kexuejainfeila.cn:3002/api/get-check-in-data?user_id=${username}&date=${date}`;

    fetch(url)
      .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
      .then(data => {
            const stars = document.querySelectorAll('.satisfaction-survey .star');
            const ratingText = document.querySelector('.satisfaction-survey .rating-text');
            const moodTexts = {
                1: '😢 很差',
                2: '😔 较差',
                3: '😐 一般',
                4: '😊 较好',
                5: '😄 很好'
            };
            if (data.moodRating) {
                currentMoodRating = data.moodRating;
                stars.forEach(star => {
                    const rating = parseInt(star.dataset.rating);
                    if (rating === currentMoodRating) {
                        star.classList.add('active');
                        ratingText.textContent = moodTexts[rating] || '今日心情';
                    } else {
                        star.classList.remove('active');
                    }
                });
            } else {
                currentMoodRating = 0;
                stars.forEach(star => {
                    star.classList.remove('active');
                });
                ratingText.textContent = '今日心情';
            }

            const completion = data.completion || 0;
            updateCompletion(completion);
            // 更新手动完成度状态
            taskCompletionStatus.manualCompletion = completion;
            // 更新手动完成度显示
            updateTaskStatusDisplay();

            const textarea = document.querySelector('textarea');
            textarea.value = data.notes || '';
        })
      .catch(error => {
            console.error('获取打卡数据失败:', error);
            const stars = document.querySelectorAll('.satisfaction-survey .star');
            const ratingText = document.querySelector('.satisfaction-survey .rating-text');
            currentMoodRating = 0;
            stars.forEach(star => {
                star.classList.remove('active');
            });
            ratingText.textContent = '今日心情';
            updateCompletion(0);
            const textarea = document.querySelector('textarea');
            textarea.value = '';
        });
}


async function sendDataToBackend(isPublish) {
    const notes = document.querySelector('textarea').value;
    const completion = calculateTotalCompletion(); // 使用计算出的总完成度
    const currentMoodRating = document.querySelector('.satisfaction-survey .star.active')?.getAttribute('data-rating');

    if (!notes.trim()) {
        alert('请记录今天的感想和收获');
        return;
    }

    if (!currentMoodRating) {
        alert('请选择今天的心情');
        return;
    }

    const moodEmoji = getMoodEmoji(currentMoodRating);
    const content = notes + ' ' + moodEmoji;

    if (!username || !avatarPath || !user.name || !content || isNaN(parseFloat(completion))) {
        alert('提交数据不完整，请检查');
        return;
    }

    if (isPublish) {
        // 走动态发布接口
        const formData = new FormData();
        formData.append('user_id', username);
        formData.append('user_avatar', avatarPath);
        formData.append('user_name', user.name);
        formData.append('content', content);
        formData.append('exercise', 0);
        formData.append('diet', 0);
        formData.append('sleep', 0);
        formData.append('completion', parseFloat(completion));

        try {
            const response = await fetch('https://www.kexuejainfeila.cn:3002/api/posts', {
                method: 'POST',
                body: formData
            });
            const data = await response.json();
            if (data.message === '动态发布成功') {
                alert('您的打卡已成功发布！');
            } else {
                alert('提交失败，请重试');
            }
        } catch (err) {
            console.error('发布失败:', err);
            alert('提交失败，请检查网络');
        }

    } else {
        try {
            const response = await fetch('https://www.kexuejainfeila.cn:3002/api/check-in', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    username: username, 
                    currentMoodRating: currentMoodRating,
                    completion: parseFloat(completion),
                    notes: content
                })
            });

            const data = await response.json();
            if (response.ok) {
                // alert(data.message);
                // 收集打卡信息
                const checkInData = getCheckInData();
                
                const iframeWrapper = document.getElementById('popupIframeWrapper');
                const iframe = document.getElementById('popupIframe');
                iframe.src = `checkin-success.html?${checkInData}`;
                iframeWrapper.style.display = 'flex';
            } else {
                alert(data.message || '提交失败');
            }

        } catch (err) {
            console.error('打卡失败:', err);
            alert('打卡失败，请检查网络');
        }
    }
}


function getMoodEmoji(rating) {
    const moodEmojis = {
        1: '😢',
        2: '😔',
        3: '😐',
        4: '😊',
        5: '😄'
    };
    return moodEmojis[rating] || '';
}

// 收集所有打卡信息
function getCheckInData() {
    const notes = document.querySelector('textarea').value || '';
    const completion = calculateTotalCompletion(); // 使用计算出的总完成度
    const currentMoodRating = document.querySelector('.satisfaction-survey .star.active')?.getAttribute('data-rating') || '0';
    const moodEmoji = getMoodEmoji(currentMoodRating);
    const userName = user ? user.name : '用户';
    const userId = username || '';
    const currentDate = globalFullDate || new Date().toISOString().split('T')[0];
    
    // 获取满意度评分
    const satisfactionRating = document.querySelector('.satisfaction-star.active')?.getAttribute('data-rating') || '0';
    
    // 获取影响选项
    const influence = document.querySelector('select').value || 'none';
    
    // 获取建议反馈
    const feedback = document.querySelector('.satisfaction-feedback').value || '';
    
    const params = new URLSearchParams({
        notes: encodeURIComponent(notes),
        completion: completion.toString(),
        moodRating: currentMoodRating,
        moodEmoji: moodEmoji,
        userName: encodeURIComponent(userName),
        userId: userId,
        date: currentDate,
        satisfactionRating: satisfactionRating,
        influence: influence,
        feedback: encodeURIComponent(feedback)
    });
    
    return params.toString();
}

document.querySelector('.submit-btn').addEventListener('click', () => {
    sendDataToBackend(false);
});

document.querySelector('.publish-btn').addEventListener('click', () => {
    sendDataToBackend(true);
});

    document.querySelector('.submit-btn').addEventListener('click', () => {
        showSubmitModal('submit');
    });

    document.querySelector('.publish-btn').addEventListener('click', () => {
        showSubmitModal('publish');
    });

async function init() {
    console.log('初始化应用');
    initCompletion();
    currentDisplayDate = new Date(); 
    initCalendar();
    initStarRating();
    initSubmitModal();
    updateCurrentFullDate();
    updateProgressStats();
    
    // 重置任务完成状态
    resetTaskStatus();

    const moodData = await fetchMoodData();
    window.moodData = moodData;
    console.log('window.moodData:', window.moodData);

    updateCalendar();
}
    window.onload = function () {
        init();
    };
});


// AI陪练功能
function openAITrainer(task, index) {
    console.log('开启AI陪练:', task, index);
    
    // 立即打开弹窗并显示等待状态
    let aiTrainerWrapper = document.getElementById('aiTrainerWrapper');
    let aiTrainerIframe = document.getElementById('aiTrainerIframe');
    
    if (aiTrainerWrapper && aiTrainerIframe) {
        console.log('找到现有弹窗，设置src');
        aiTrainerIframe.src = 'ai-trainer-popup.html';
        aiTrainerWrapper.style.display = 'flex';
        // 保存task信息
        aiTrainerIframe.dataset.task = task;
        // 立即发送等待状态消息
        aiTrainerIframe.onload = function() {
            console.log('iframe加载完成，发送等待状态');
            setTimeout(() => {
                try {
                    aiTrainerIframe.contentWindow.postMessage({ 
                        status: 'loading', 
                        task: task 
                    }, '*');
                    console.log('等待状态消息发送成功');
                } catch (e) {
                    console.error('等待状态消息发送失败:', e);
                }
            }, 100);
        };
    } else {
        console.log('创建新弹窗');
        const newIframe = createAITrainerModal();
        if (newIframe) {
            console.log('新iframe创建完成，设置onload');
            // 保存task信息
            newIframe.dataset.task = task;
            newIframe.onload = function() {
                console.log('新iframe加载完成，发送等待状态');
                setTimeout(() => {
                    try {
                        newIframe.contentWindow.postMessage({ 
                            status: 'loading', 
                            task: task 
                        }, '*');
                        console.log('新iframe等待状态消息发送成功');
                    } catch (e) {
                        console.error('新iframe等待状态消息发送失败:', e);
                    }
                }, 100);
            };
            newIframe.src = 'ai-trainer-popup.html';
        } else {
            console.error('iframe创建失败');
        }
    }
    
    // 1. 向后端请求音频
    fetch('https://www.kexuejainfeila.cn:3001/api/generate-audio', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            content: task
        })
    })
    .then(res => {
        if (!res.ok) {
            throw new Error('音频生成失败');
        }
        return res.blob(); // 直接获取音频blob
    })
    .then(blob => {
        // 创建音频URL
        const audioUrl = URL.createObjectURL(blob);
        console.log('音频URL创建成功:', audioUrl);
        
        // 发送音频URL到iframe
        const iframe = document.getElementById('aiTrainerIframe');
        if (iframe && iframe.contentWindow) {
            try {
                iframe.contentWindow.postMessage({ 
                    status: 'ready', 
                    audioUrl: audioUrl, 
                    task: task 
                }, '*');
                console.log('音频URL发送成功');
            } catch (e) {
                console.error('音频URL发送失败:', e);
            }
        }
    })
    .catch(err => {
        console.error('音频获取失败:', err);
        // 发送错误状态到iframe
        const iframe = document.getElementById('aiTrainerIframe');
        if (iframe && iframe.contentWindow) {
            try {
                iframe.contentWindow.postMessage({ 
                    status: 'error', 
                    error: err.message 
                }, '*');
                console.log('错误状态发送成功');
            } catch (e) {
                console.error('错误状态发送失败:', e);
            }
        }
    });
}

// 创建AI陪练弹窗
function createAITrainerModal() {
    // 检查是否已存在
    if (document.getElementById('aiTrainerWrapper')) {
        return;
    }
    
    const wrapper = document.createElement('div');
    wrapper.id = 'aiTrainerWrapper';
    wrapper.style.cssText = `
        display: none;
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(0,0,0,0.5);
        z-index: 10000;
        justify-content: center;
        align-items: center;
    `;
    
    const modal = document.createElement('div');
    modal.style.cssText = `
        position: relative;
        width: 90%;
        max-width: 500px;
        height: 80%;
        max-height: 700px;
        background: #fff;
        border-radius: 15px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.3);
        overflow: hidden;
        animation: modalSlideIn 0.4s ease-out;
    `;
    
    const closeBtn = document.createElement('button');
    closeBtn.innerHTML = '×';
    closeBtn.style.cssText = `
        position: absolute;
        top: 15px;
        right: 15px;
        width: 30px;
        height: 30px;
        border: none;
        background: transparent;
        font-size: 20px;
        color: #999;
        cursor: pointer;
        z-index: 10001;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 50%;
        transition: all 0.3s;
    `;
    
    closeBtn.onclick = closeAITrainerModal;
    closeBtn.onmouseover = function() {
        this.style.background = 'rgba(0,0,0,0.1)';
        this.style.color = '#666';
    };
    closeBtn.onmouseout = function() {
        this.style.background = 'transparent';
        this.style.color = '#999';
    };
    
    const iframe = document.createElement('iframe');
    iframe.id = 'aiTrainerIframe';
    iframe.style.cssText = `
        width: 100%;
        height: 100%;
        border: none;
        border-radius: 15px;
    `;
    
    modal.appendChild(closeBtn);
    modal.appendChild(iframe);
    wrapper.appendChild(modal);
    document.body.appendChild(wrapper);
    
    // 显示弹窗
    wrapper.style.display = 'flex';
    
    // 点击背景关闭弹窗
    wrapper.addEventListener('click', function(e) {
        if (e.target === wrapper) {
            closeAITrainerModal();
        }
    });
    
    return iframe; // 返回iframe元素
}

// 关闭AI陪练弹窗
function closeAITrainerModal() {
    const wrapper = document.getElementById('aiTrainerWrapper');
    if (wrapper) {
        wrapper.style.display = 'none';
        const iframe = document.getElementById('aiTrainerIframe');
        if (iframe) {
            // 通知iframe清理音频资源
            iframe.contentWindow.postMessage({ action: 'cleanup' }, '*');
            iframe.src = '';
        }
    }
}

// 运动打卡功能
function openExerciseCheckin(task, index) {
    console.log('运动打卡:', task, index);
    openUploadModal('运动打卡', `为"${task}"上传运动照片`, 'exercise', task, index);
}

// AI食谱功能
function openAIRecipe(item, index) {
    console.log('开启AI食谱:', item, index);
    
    // 创建AI食谱弹窗
    const aiRecipeWrapper = document.getElementById('aiRecipeWrapper');
    const aiRecipeIframe = document.getElementById('aiRecipeIframe');
    
    if (aiRecipeWrapper && aiRecipeIframe) {
        // 设置iframe的src为ai-recipe-guide.html
        aiRecipeIframe.src = 'ai-recipe-guide.html';
        // 显示弹窗
        aiRecipeWrapper.style.display = 'flex';
    } else {
        // 如果DOM元素不存在，动态创建
        createAIRecipeModal();
    }
}

// 创建AI食谱弹窗
function createAIRecipeModal() {
    // 检查是否已存在
    if (document.getElementById('aiRecipeWrapper')) {
        return;
    }
    
    const wrapper = document.createElement('div');
    wrapper.id = 'aiRecipeWrapper';
    wrapper.style.cssText = `
        display: none;
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(0,0,0,0.5);
        z-index: 10000;
        justify-content: center;
        align-items: center;
    `;
    
    const modal = document.createElement('div');
    modal.id = 'aiRecipeModal';
    modal.style.cssText = `
        position: relative;
        width: 90%;
        max-width: 500px;
        height: 80%;
        max-height: 700px;
        background: #fff;
        border-radius: 15px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.3);
        overflow: hidden;
        animation: modalSlideIn 0.4s ease-out;
        transition: all 0.3s ease;
    `;
    
    const closeBtn = document.createElement('button');
    closeBtn.innerHTML = '×';
    closeBtn.style.cssText = `
        position: absolute;
        top: 15px;
        right: 15px;
        width: 30px;
        height: 30px;
        border: none;
        background: transparent;
        font-size: 20px;
        color: #999;
        cursor: pointer;
        z-index: 10001;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 50%;
        transition: all 0.3s;
    `;
    
    closeBtn.onclick = closeAIRecipeModal;
    closeBtn.onmouseover = function() {
        this.style.background = 'rgba(0,0,0,0.1)';
        this.style.color = '#666';
    };
    closeBtn.onmouseout = function() {
        this.style.background = 'transparent';
        this.style.color = '#999';
    };
    
    const iframe = document.createElement('iframe');
    iframe.id = 'aiRecipeIframe';
    iframe.src = 'ai-recipe-guide.html';
    iframe.style.cssText = `
        width: 100%;
        height: 100%;
        border: none;
        border-radius: 15px;
    `;
    
    modal.appendChild(closeBtn);
    modal.appendChild(iframe);
    wrapper.appendChild(modal);
    document.body.appendChild(wrapper);
    
    // 显示弹窗
    wrapper.style.display = 'flex';
    
    // 点击背景关闭弹窗
    wrapper.addEventListener('click', function(e) {
        if (e.target === wrapper) {
            closeAIRecipeModal();
        }
    });
    
    // 监听来自iframe的消息，用于调整弹窗大小
    window.addEventListener('message', function(event) {
        if (event.data === 'expand-recipe-modal') {
            expandRecipeModal();
        } else if (event.data === 'restore-recipe-modal') {
            restoreRecipeModal();
        } else if (event.data && event.data.action === 'retry') {
            // 处理AI陪练重新尝试
            const iframe = document.getElementById('aiTrainerIframe');
            if (iframe) {
                const task = iframe.dataset.task || '运动训练';
                console.log('重新尝试AI陪练:', task);
                // 重新请求音频
                fetch('https://www.kexuejainfeila.cn:3001/api/generate-audio', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        content: task
                    })
                })
                .then(res => {
                    if (!res.ok) {
                        throw new Error('音频生成失败');
                    }
                    return res.blob();
                })
                .then(blob => {
                    const audioUrl = URL.createObjectURL(blob);
                    console.log('重新尝试音频URL创建成功:', audioUrl);
                    
                    iframe.contentWindow.postMessage({ 
                        status: 'ready', 
                        audioUrl: audioUrl, 
                        task: task 
                    }, '*');
                })
                .catch(err => {
                    console.error('重新尝试音频获取失败:', err);
                    iframe.contentWindow.postMessage({ 
                        status: 'error', 
                        error: err.message 
                    }, '*');
                });
            }
        }
    });
}

// 扩展AI食谱弹窗到正常大小
function expandRecipeModal() {
    const modal = document.getElementById('aiRecipeModal');
    if (modal) {
        modal.style.cssText = `
            position: relative;
            width: 95%;
            max-width: 1200px;
            height: 95%;
            max-height: 900px;
            background: #fff;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
            overflow: hidden;
            transition: all 0.3s ease;
        `;
    }
}

// 恢复AI食谱弹窗到原始大小
function restoreRecipeModal() {
    const modal = document.getElementById('aiRecipeModal');
    if (modal) {
        modal.style.cssText = `
            position: relative;
            width: 90%;
            max-width: 500px;
            height: 80%;
            max-height: 700px;
            background: #fff;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
            overflow: hidden;
            transition: all 0.3s ease;
        `;
    }
}

// 关闭AI食谱弹窗
function closeAIRecipeModal() {
    const wrapper = document.getElementById('aiRecipeWrapper');
    if (wrapper) {
        wrapper.style.display = 'none';
        const iframe = document.getElementById('aiRecipeIframe');
        if (iframe) {
            iframe.src = '';
        }
        
        // 恢复弹窗到原始大小
        restoreRecipeModal();
    }
}

// 餐食打卡功能
function openMealCheckin(item, index) {
    console.log('餐食打卡:', item, index);
    openUploadModal('餐食打卡', `为"${item}"上传用餐照片`, 'meal', item, index);
}

// 打开上传模态窗口
function openUploadModal(title, subtitle, type, content, index) {
    const modal = document.getElementById('uploadModal');
    const titleElement = document.getElementById('uploadTitle');
    const subtitleElement = document.getElementById('uploadSubtitle');
    const imagePreview = document.getElementById('imagePreview');
    const feelingInput = document.getElementById('feelingInput');
    
    // 设置标题和副标题
    titleElement.textContent = `📸 ${title}`;
    subtitleElement.textContent = subtitle;
    
    // 重置表单
    imagePreview.style.display = 'none';
    imagePreview.src = '';
    feelingInput.value = '';
    document.getElementById('imageInput').value = '';
    
    // 保存当前上传的信息
    modal.dataset.type = type;
    modal.dataset.content = content;
    modal.dataset.index = index;
    
    // 显示模态窗口
    modal.classList.add('show');
}

// 关闭上传模态窗口
function closeUploadModal() {
    const modal = document.getElementById('uploadModal');
    modal.classList.remove('show');
}

// 处理上传确认
function handleUploadSubmit() {
    const modal = document.getElementById('uploadModal');
    const type = modal.dataset.type;
    const content = modal.dataset.content;
    const index = modal.dataset.index;
    const feeling = document.getElementById('feelingInput').value;
    const imageInput = document.getElementById('imageInput');
    
    if (!imageInput.files[0]) {
        alert('请选择要上传的图片');
        return;
    }
    
    if (!feeling.trim()) {
        alert('请分享一下您的感受');
        return;
    }
    
    // 这里可以添加实际的上传逻辑
    console.log('上传数据:', {
        type,
        content,
        index,
        feeling,
        image: imageInput.files[0]
    });
    
    // 模拟上传成功
    showNotification(`${type === 'exercise' ? '运动' : '餐食'}打卡成功！`);
    
    // 标记按钮为已打卡状态
    markAsChecked(type, index);
    
    // 更新任务完成状态
    if (type === 'exercise') {
        updateTaskStatus('exerciseCheckin', index, true);
    } else if (type === 'meal') {
        updateTaskStatus('mealCheckin', index, true);
    }
    
    // 关闭模态窗口
    closeUploadModal();
}

// 标记按钮为已打卡状态
function markAsChecked(type, index) {
    const buttonClass = type === 'exercise' ? '.exercise-checkin-btn' : '.checkin-btn';
    const buttons = document.querySelectorAll(buttonClass);
    if (buttons[index]) {
        buttons[index].textContent = '已打卡';
        buttons[index].classList.add('checked');
    }
}

// 显示通知
function showNotification(message) {
    const notification = document.createElement('div');
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: linear-gradient(135deg, #4CAF50, #45a049);
        color: white;
        padding: 12px 20px;
        border-radius: 8px;
        z-index: 9999;
        font-size: 14px;
        box-shadow: 0 4px 12px rgba(76, 175, 80, 0.3);
        animation: slideInRight 0.3s ease-out;
    `;
    notification.textContent = message;
    document.body.appendChild(notification);
    
    setTimeout(() => {
        if (notification.parentNode) {
            notification.style.animation = 'slideInRight 0.3s ease-in reverse';
            setTimeout(() => notification.remove(), 300);
        }
    }, 3000);
}

document.addEventListener('DOMContentLoaded', () => {
    checkIfSubmittedToday();
});

// 计算总任务完成度
function calculateTotalCompletion() {
    const completedExerciseTasks = taskCompletionStatus.exerciseCheckins.filter(Boolean).length;
    const completedMealTasks = taskCompletionStatus.mealCheckins.filter(Boolean).length;
    const totalTasks = taskCompletionStatus.exerciseCheckins.length + taskCompletionStatus.mealCheckins.length;
    
    // 计算自动完成度（仅用于显示，不影响总完成度）
    let autoTaskCompletion = 0;
    if (totalTasks > 0) {
        const completedTasks = completedExerciseTasks + completedMealTasks;
        autoTaskCompletion = (completedTasks / totalTasks) * 100; // 自动任务完成度
    }
    
    // 手动完成度直接控制总完成度
    const totalCompletion = taskCompletionStatus.manualCompletion;
    
    // 更新UI显示（不触发重新计算）
    const completionValue = document.querySelector('.completion-value');
    const completionProgress = document.querySelector('.completion-progress');
    const completionHandle = document.querySelector('.completion-handle');
    
    if (completionValue) {
        completionValue.textContent = `${totalCompletion}%`;
    }
    if (completionProgress) {
        completionProgress.style.width = `${totalCompletion}%`;
    }
    if (completionHandle) {
        completionHandle.style.left = `${totalCompletion}%`;
    }
    
    // 更新plan-progress区域
    updatePlanProgress(totalCompletion, completedExerciseTasks + completedMealTasks, totalTasks);
    
    return totalCompletion;
}

// 更新plan-progress区域
function updatePlanProgress(completion, completedTasks, totalTasks) {
    const planProgress = document.querySelector('.plan-progress .progress');
    const planProgressCount = document.querySelector('.plan-progress .progress-count');
    
    if (planProgress) {
        planProgress.style.width = `${completion}%`;
    }
    
    if (planProgressCount) {
        if (totalTasks > 0) {
            const autoCompletion = Math.round((completedTasks / totalTasks) * 100);
            planProgressCount.textContent = `${completedTasks}/${totalTasks}任务 (自动:${autoCompletion}%)`;
        } else {
            planProgressCount.textContent = `${completion}%`;
        }
    }
}

// 更新任务完成状态
function updateTaskStatus(taskType, index, completed) {
    if (taskType === 'exerciseCheckin') {
        // 确保数组长度足够
        while (taskCompletionStatus.exerciseCheckins.length <= index) {
            taskCompletionStatus.exerciseCheckins.push(false);
        }
        taskCompletionStatus.exerciseCheckins[index] = completed;
    } else if (taskType === 'mealCheckin') {
        // 确保数组长度足够
        while (taskCompletionStatus.mealCheckins.length <= index) {
            taskCompletionStatus.mealCheckins.push(false);
        }
        taskCompletionStatus.mealCheckins[index] = completed;
    }
    
    calculateTotalCompletion();
    
    // 更新按钮状态
    updateButtonStatus(taskType, index, completed);
    
    // 更新任务状态显示区域
    updateTaskStatusDisplay();
}

// 更新按钮状态
function updateButtonStatus(taskType, index, completed) {
    let buttonSelector = '';
    let buttonText = '';
    
    if (taskType === 'exerciseCheckin') {
        buttonSelector = '.exercise-checkin-btn';
        buttonText = completed ? '已打卡' : '打卡';
    } else if (taskType === 'mealCheckin') {
        buttonSelector = '.checkin-btn';
        buttonText = completed ? '已打卡' : '打卡';
    }
    
    if (buttonSelector) {
        const buttons = document.querySelectorAll(buttonSelector);
        if (buttons[index]) {
            buttons[index].textContent = buttonText;
            if (completed) {
                buttons[index].classList.add('completed');
            } else {
                buttons[index].classList.remove('completed');
            }
        }
    }
}

// 更新任务状态显示区域
function updateTaskStatusDisplay() {
    const taskStatusGrid = document.getElementById('task-status-grid');
    if (!taskStatusGrid) return;
    
    let html = '';
    
    // 添加运动任务状态
    taskCompletionStatus.exerciseCheckins.forEach((completed, index) => {
        html += `
            <div class="task-status-item ${completed ? 'completed' : ''}" id="exercise-checkin-${index}-status">
                <span class="task-icon">🏃</span>
                <span class="task-name">运动任务${index + 1}</span>
                <span class="task-status">${completed ? '已完成' : '未完成'}</span>
            </div>
        `;
    });
    
    // 添加餐食任务状态
    taskCompletionStatus.mealCheckins.forEach((completed, index) => {
        html += `
            <div class="task-status-item ${completed ? 'completed' : ''}" id="meal-checkin-${index}-status">
                <span class="task-icon">🍽️</span>
                <span class="task-name">餐食任务${index + 1}</span>
                <span class="task-status">${completed ? '已完成' : '未完成'}</span>
            </div>
        `;
    });
    
    // 计算自动完成度
    const completedExerciseTasks = taskCompletionStatus.exerciseCheckins.filter(Boolean).length;
    const completedMealTasks = taskCompletionStatus.mealCheckins.filter(Boolean).length;
    const totalTasks = taskCompletionStatus.exerciseCheckins.length + taskCompletionStatus.mealCheckins.length;
    let autoTaskCompletion = 0;
    if (totalTasks > 0) {
        const completedTasks = completedExerciseTasks + completedMealTasks;
        autoTaskCompletion = Math.round((completedTasks / totalTasks) * 100);
    }
    
    // 添加自动完成度状态（仅作参考）
    html += `
        <div class="task-status-item" id="auto-completion-status">
            <span class="task-icon">📈</span>
            <span class="task-name">自动完成度</span>
            <span class="task-status">${autoTaskCompletion}%</span>
        </div>
    `;
    
    // 添加手动完成度状态
    html += `
        <div class="task-status-item" id="manual-completion-status">
            <span class="task-icon">📊</span>
            <span class="task-name">手动完成度</span>
            <span class="task-status">${taskCompletionStatus.manualCompletion}%</span>
        </div>
    `;
    
    taskStatusGrid.innerHTML = html;
    
    // 更新总完成度显示
    const totalCompletion = calculateTotalCompletion();
    const totalElement = document.getElementById('total-completion-value');
    if (totalElement) {
        totalElement.textContent = `${totalCompletion}%`;
    }
}

// 重置任务状态
function resetTaskStatus() {
    taskCompletionStatus = {
        exerciseCheckins: [],
        mealCheckins: [],
        manualCompletion: 0
    };
    calculateTotalCompletion();
    
    // 重置所有按钮状态
    const allButtons = document.querySelectorAll('.exercise-checkin-btn, .checkin-btn');
    allButtons.forEach(button => {
        button.classList.remove('completed');
        if (button.classList.contains('exercise-checkin-btn')) {
            button.textContent = '打卡';
        } else if (button.classList.contains('checkin-btn')) {
            button.textContent = '打卡';
        }
    });
    
    // 重置任务状态显示区域
    updateTaskStatusDisplay();
    
    // 重置plan-progress区域
    updatePlanProgress(0, 0, 0);
}

// 手动触发总完成度计算
function refreshTotalCompletion() {
    calculateTotalCompletion();
    // 更新手动完成度显示
    updateTaskStatusDisplay();
}