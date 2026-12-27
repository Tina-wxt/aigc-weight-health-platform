let globalFullDate = '';
let userId = 2;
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
        const dateString = `${year}-${month + 1}-${i}`;
        const isToday = isSameDay(currentDate, today) ? 'today' : '';
        const isSelected = selectedDates.has(dateString) ? 'selected' : '';
        const isFuture = currentDate > today ? 'future' : '';
        const isPast = currentDate < minDate ? 'past' : '';
        const isBeyondMax = currentDate > maxDate ? 'beyond' : '';
        
        daysHTML += `<div class="day ${isToday} ${isSelected} ${isFuture} ${isPast} ${isBeyondMax}" 
                     data-date="${dateString}">${i}</div>`;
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
        document.querySelector('.current-full-date').textContent = `${year}年${formattedMonth}月${formattedDate}日`;
        globalFullDate = `${year}-${formattedMonth}-${formattedDate}`;
        refreshDailyPlan();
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

    loadDayData(selectedDate);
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

            star.addEventListener('mouseover', function() {
                const rating = this.getAttribute('data-rating');
                stars.forEach(s => {
                    if (s.getAttribute('data-rating') <= rating) {
                        s.classList.add('active');
                    } else {
                        s.classList.remove('active');
                    }
                });
            });

            star.addEventListener('mouseout', function() {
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


    // 星星评分功能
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


    // 进度条拖动事件
    const completionBar = document.querySelector('.completion-bar');
    const completionProgress = document.querySelector('.completion-progress');
    const completionHandle = document.querySelector('.completion-handle');
    const completionValue = document.querySelector('.completion-value');

    // 点击进度条直接设置进度
    completionBar.addEventListener('click', function (e) {
        const rect = this.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const width = rect.width;
        const percentage = Math.round((x / width) * 100);

        // 限制百分比在0-100之间
        const validPercentage = Math.max(0, Math.min(100, percentage));

        // 更新进度
        updateCompletion(validPercentage);
    });

    // 拖动开始
    completionHandle.addEventListener('mousedown', function (e) {
        isDragging = true;
        startX = e.clientX;
        startWidth = completionProgress.offsetWidth;

        // 添加拖动状态样式
        completionHandle.classList.add('dragging');

        // 添加全局鼠标事件监听
        document.addEventListener('mousemove', handleDrag);
        document.addEventListener('mouseup', stopDrag);

        // 防止拖动时选中文本
        e.preventDefault();
    });

    // 拖动过程
    function handleDrag(e) {
        if (!isDragging) return;

        const deltaX = e.clientX - startX;
        const barWidth = completionBar.offsetWidth;
        const newWidth = Math.max(0, Math.min(barWidth, startWidth + deltaX));
        const percentage = Math.round((newWidth / barWidth) * 100);

        // 限制百分比在0-100之间
        const validPercentage = Math.max(0, Math.min(100, percentage));

        // 更新进度
        updateCompletion(validPercentage);
    }

    // 拖动结束
    function stopDrag() {
        isDragging = false;
        completionHandle.classList.remove('dragging');

        // 移除全局鼠标事件监听
        document.removeEventListener('mousemove', handleDrag);
        document.removeEventListener('mouseup', stopDrag);
    }

    // 更新完成度
    function updateCompletion(percentage) {
        // 使用 requestAnimationFrame 实现平滑动画
        requestAnimationFrame(() => {
            completionProgress.style.width = `${percentage}%`;
            completionHandle.style.left = `${percentage}%`;
            completionValue.textContent = `${percentage}%`;
        });
    }

    // 更新心情星级显示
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

    // 心情评分事件
    document.querySelectorAll('.satisfaction-survey .star').forEach(star => {
        star.addEventListener('click', function () {
            const rating = parseInt(this.dataset.rating);
            // 如果点击的是当前已选中的表情，则取消选中
            if (rating === currentMoodRating) {
                currentMoodRating = 0;
            } else {
                currentMoodRating = rating;
            }
            updateMoodStars();
        });
    });

    // 打卡提交
    document.querySelector('.submit-btn').addEventListener('click', async function () {
        const notes = document.querySelector('textarea').value;
        const mood = document.querySelector('select').value;
        const moodNotes = document.querySelector('.satisfaction-feedback').value;
        const completion = document.querySelector('.completion-value').textContent;
        const currentMoodRating = document.querySelector('.satisfaction-survey .star.active')?.getAttribute('data-rating');

        if (!notes.trim()) {
            alert('请记录今天的感想和收获');
            return;
        }

        if (!currentMoodRating) {
            alert('请选择今天的心情');
            return;
        }

        try {
            const response = await fetch('http://127.0.0.1:5000/api/submitCheckIn', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${sessionStorage.getItem('token')}` // 如果有token认证，添加此头信息
                },
                body: JSON.stringify({
                    notes,
                    mood,
                    moodNotes,
                    completion,
                    currentMoodRating,
                    userId: userId, 
                    date: globalFullDate 
                })
            });

            const data = await response.json();
            if (data.success) {
                alert('打卡成功');
            } else {
                alert('打卡失败，请重试');
            }
        } catch (error) {
            console.error('提交打卡记录失败:', error);
            alert('打卡失败，请检查网络连接');
        }
    });


    // 月份和年份导航按钮事件
    document.querySelector('.prev-month').addEventListener('click', () => changeMonth(-1));
    document.querySelector('.next-month').addEventListener('click', () => changeMonth(1));
    document.querySelector('.prev-year').addEventListener('click', () => changeYear(-1));
    document.querySelector('.next-year').addEventListener('click', () => changeYear(1));

    // 键盘事件处理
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

    // 初始化进度条为零
    function initCompletion() {
        const completionProgress = document.querySelector('.completion-progress');
        const completionHandle = document.querySelector('.completion-handle');
        const completionValue = document.querySelector('.completion-value');

        // 设置初始值为0
        completionProgress.style.width = '0%';
        completionHandle.style.left = '0%';
        completionValue.textContent = '0%';
    }

    const isLoggedIn = sessionStorage.getItem('isLoggedIn') === 'true';
    const user = sessionStorage.getItem('user') ? JSON.parse(sessionStorage.getItem('user')) : null;
    const avatarPath = sessionStorage.getItem('avatarPath');

    // 如果用户已登录，显示用户名
    if (isLoggedIn && user && user.name) {
      document.getElementById('user').textContent = user.name;
        userId = user.id;
        const avatarImg = document.getElementById('avatar');
        if (avatarPath && avatarImg) {
            const correctedAvatarPath = 'python/' + avatarPath.replace(/\\/g, '/');
            console.log("头像路径：", correctedAvatarPath);
            avatarImg.src = correctedAvatarPath;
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
         exerciseTasks.innerHTML = '<div class="task"><span class="task-icon">🏃</span><span class="task-desc">晨跑 30 分钟，保持平稳速度</span></div>';
         const dietItems = document.getElementById('diet-items');
         dietItems.innerHTML = '<div class="diet-item"><span class="diet-icon">🍳</span><span>糙米饭 + 鸡胸肉 + 西兰花</span></div>';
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
  
  // 确认按钮事件
  confirmBtn.addEventListener('click', () => {
    if (hasSubmittedToday) {
      sendDataToBackend(submissionType === 'publish');
      hasSubmittedToday = true;
    }
    closeModal();
  });
  
  // 取消按钮事件
  cancelBtn.addEventListener('click', closeModal);
  
  // 点击蒙层关闭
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
      showModal('打卡成功', type === 'publish' ? '您的打卡已成功发布！' : '您的打卡信息已成功提交！');
      hasSubmittedToday = true;
    }
  };
}

document.querySelector('.submit-btn').addEventListener('click', () => {
  showSubmitModal('submit');
});

document.querySelector('.publish-btn').addEventListener('click', () => {
  showSubmitModal('publish');
});

    function init() {
        console.log('初始化应用');
        initCompletion();
        initCalendar();
        initStarRating();
        initSubmitModal();
        updateCurrentFullDate();
        updateProgressStats();
        loadUserInfo();

        if (checkLogin()) {
            loadDayData(new Date());
        } else {
            window.location.href = "login.html";
        }
    }

    window.onload = function () {
        init();
    };

});
async function checkIfSubmittedToday() {
  try {
    const response = await fetch('/api/checkSubmission?date=' + new Date().toISOString().split('T')[0]);
    const data = await response.json();
    hasSubmittedToday = data.hasSubmitted;
  } catch (error) {
    console.error('检查打卡状态失败:', error);
  }
}

document.addEventListener('DOMContentLoaded', () => {
  checkIfSubmittedToday();
});