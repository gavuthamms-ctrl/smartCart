-- Smart Cart MySQL Migration Dump
SET FOREIGN_KEY_CHECKS = 0;

-- Dumping data for table `users`
INSERT INTO `users` (`id`, `name`, `email`, `phone`, `password_hash`, `role`, `created_at`) VALUES (1, 'Admin User', 'admin@smartcart.com', '9999999999', '$2b$12$COnAEW0coxX7AkQYRURUqeJApaAUUQjKXRsWPpzkpsMuXTgz.Jp9C', 'admin', '2026-08-01 15:18:49.422494');
INSERT INTO `users` (`id`, `name`, `email`, `phone`, `password_hash`, `role`, `created_at`) VALUES (2, 'Test Customer', 'customer@smartcart.com', '8888888888', '$2b$12$DRAojCoc7i3MiviB1.IGxuYIFUm/xSUBt3ni50kW1illoopR.fIj2', 'customer', '2026-08-01 15:18:49.422503');
INSERT INTO `users` (`id`, `name`, `email`, `phone`, `password_hash`, `role`, `created_at`) VALUES (3, 'Alpha Suppliers', 'supplier@smartcart.com', '7777777777', '$2b$12$wkCf9hAr./3g8l9Z6/n5cez2.qX5QikelSlgdrD/PNPWfT2uk/rdW', 'supplier', '2026-08-01 15:18:49.422505');
INSERT INTO `users` (`id`, `name`, `email`, `phone`, `password_hash`, `role`, `created_at`) VALUES (4, 'Gavutham', 'gavutham.ms@gmail.com', NULL, '$2b$12$WygK6PqtGapEIWvgnNgjP.g3Xh.Gu6KCDmtogMOZxLYCYwvyuY0I2', 'customer', '2026-08-01 15:45:44.682329');

-- Dumping data for table `categories`
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (1, 'Earbuds', 'earbuds', NULL, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (2, 'TWS', 'earbuds-tws', 1, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (3, 'Neckband-style', 'earbuds-neckband-style', 1, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (4, 'Gaming', 'earbuds-gaming', 1, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (5, 'ANC', 'earbuds-anc', 1, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (6, 'Sports', 'earbuds-sports', 1, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (7, 'Neckbands', 'neckbands', NULL, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (8, 'Bluetooth 5.x', 'neckbands-bluetooth-5x', 7, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (9, 'Magnetic', 'neckbands-magnetic', 7, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (10, 'Sports', 'neckbands-sports', 7, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (11, 'Long-battery', 'neckbands-long-battery', 7, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (12, 'Smartwatches', 'smartwatches', NULL, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (13, 'Fitness', 'smartwatches-fitness', 12, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (14, 'AMOLED', 'smartwatches-amoled', 12, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (15, 'Calling', 'smartwatches-calling', 12, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (16, 'Kids', 'smartwatches-kids', 12, 7);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (17, 'Accessories', 'accessories', NULL, 10);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (18, 'Cases', 'accessories-cases', 17, 10);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (19, 'Cables', 'accessories-cables', 17, 10);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (20, 'Chargers', 'accessories-chargers', 17, 10);
INSERT INTO `categories` (`id`, `name`, `slug`, `parent_id`, `return_window_days`) VALUES (21, 'Replacement tips', 'accessories-replacement-tips', 17, 10);

-- Dumping data for table `sellers`
INSERT INTO `sellers` (`id`, `name`, `type`, `status`) VALUES (1, 'Smart Cart', 'smart_cart_direct', 'active');

-- Dumping data for table `addresses`
INSERT INTO `addresses` (`id`, `user_id`, `name`, `phone`, `pincode`, `line1`, `city`, `state`, `is_default`) VALUES (1, 2, 'Test Customer Home', '8888888888', '110001', '123, Luxury Tower, Connaught Place', 'New Delhi', 'Delhi', 1);
INSERT INTO `addresses` (`id`, `user_id`, `name`, `phone`, `pincode`, `line1`, `city`, `state`, `is_default`) VALUES (2, 1, 'Test Buyer', '9876543210', '560001', '123 Test Street', 'Bengaluru', 'Karnataka', 0);

-- Dumping data for table `coupons`
INSERT INTO `coupons` (`id`, `code`, `type`, `value`, `max_discount_cap`, `min_cart_value`, `category_restriction`, `payment_method_restriction`, `starts_at`, `expires_at`, `usage_limit_total`, `usage_limit_per_user`, `times_used`, `active`) VALUES (1, 'SAVE10', 'percent', 10.0, NULL, 100.0, NULL, NULL, '2026-07-31 15:18:49.430884', '2026-08-31 15:18:49.430899', 1000, 1, 0, 1);
INSERT INTO `coupons` (`id`, `code`, `type`, `value`, `max_discount_cap`, `min_cart_value`, `category_restriction`, `payment_method_restriction`, `starts_at`, `expires_at`, `usage_limit_total`, `usage_limit_per_user`, `times_used`, `active`) VALUES (2, 'FLAT500', 'flat', 500.0, NULL, 2000.0, NULL, NULL, '2026-07-31 15:18:49.430950', '2026-08-31 15:18:49.430954', 500, 1, 0, 1);
INSERT INTO `coupons` (`id`, `code`, `type`, `value`, `max_discount_cap`, `min_cart_value`, `category_restriction`, `payment_method_restriction`, `starts_at`, `expires_at`, `usage_limit_total`, `usage_limit_per_user`, `times_used`, `active`) VALUES (3, 'EXPIRED50', 'percent', 50.0, NULL, 100.0, NULL, NULL, '2026-07-27 15:18:49.430978', '2026-07-31 15:18:49.430982', 100, 1, 0, 1);
INSERT INTO `coupons` (`id`, `code`, `type`, `value`, `max_discount_cap`, `min_cart_value`, `category_restriction`, `payment_method_restriction`, `starts_at`, `expires_at`, `usage_limit_total`, `usage_limit_per_user`, `times_used`, `active`) VALUES (4, 'TESTDISCOUNT', 'flat', 100.0, NULL, 150.0, NULL, NULL, '2026-08-10 02:02:18.958188', '2026-08-12 02:02:18.958293', 10, 1, 0, 1);

-- Dumping data for table `suppliers`
INSERT INTO `suppliers` (`id`, `name`, `contact_email`, `contact_phone`, `dispatch_pincode`, `avg_dispatch_days`, `active`, `created_at`) VALUES (1, 'Apex Electronics', 'apex@smartcart.com', '9999988888', '110001', 1, 1, '2026-08-01 15:18:49.882073');
INSERT INTO `suppliers` (`id`, `name`, `contact_email`, `contact_phone`, `dispatch_pincode`, `avg_dispatch_days`, `active`, `created_at`) VALUES (2, 'Global Dropship', 'global@smartcart.com', '9999977777', '400001', 3, 1, '2026-08-01 15:18:49.882078');

-- Dumping data for table `products`
INSERT INTO `products` (`id`, `title`, `brand`, `category_id`, `seller_id`, `description`, `specs_json`, `mrp`, `selling_price`, `discount_percent`, `rating_avg`, `rating_count`, `units_sold_7d`, `is_deal`, `deal_end_time`, `active`, `slug`, `hsn_code`, `created_at`) VALUES (1, 'SonicSound Airbud Pro', 'SonicSound', 5, 1, 'Active Noise Cancelling TWS with premium lightweight design.', '{"Warranty": "1 Year", "Brand": "SonicSound"}', 4999, 2999, 40, 4.6, 128, 540, 1, '2026-08-02 05:30:16.526869', 1, 'sonicsound-airbud-pro', '8518', '2026-08-01 15:18:49.455186');
INSERT INTO `products` (`id`, `title`, `brand`, `category_id`, `seller_id`, `description`, `specs_json`, `mrp`, `selling_price`, `discount_percent`, `rating_avg`, `rating_count`, `units_sold_7d`, `is_deal`, `deal_end_time`, `active`, `slug`, `hsn_code`, `created_at`) VALUES (2, 'Elite Buds Gaming Edition', 'Elite', 4, 1, 'Low latency wireless gaming earbuds with RGB lights.', '{"Warranty": "1 Year", "Brand": "Elite"}', 2999, 1499, 50, 4.2, 92, 210, 0, NULL, 1, 'elite-buds-gaming-edition', '8518', '2026-08-01 15:18:49.492971');
INSERT INTO `products` (`id`, `title`, `brand`, `category_id`, `seller_id`, `description`, `specs_json`, `mrp`, `selling_price`, `discount_percent`, `rating_avg`, `rating_count`, `units_sold_7d`, `is_deal`, `deal_end_time`, `active`, `slug`, `hsn_code`, `created_at`) VALUES (3, 'Sports Grip Action TWS', 'Grip', 6, 1, 'Secure-fit ear hook sports TWS with deep bass booster.', '{"Warranty": "1 Year", "Brand": "Grip"}', 3999, 2399, 40, 4.5, 64, 98, 1, '2026-08-02 07:30:16.526869', 1, 'sports-grip-action-tws', '8518', '2026-08-01 15:18:49.521667');
INSERT INTO `products` (`id`, `title`, `brand`, `category_id`, `seller_id`, `description`, `specs_json`, `mrp`, `selling_price`, `discount_percent`, `rating_avg`, `rating_count`, `units_sold_7d`, `is_deal`, `deal_end_time`, `active`, `slug`, `hsn_code`, `created_at`) VALUES (4, 'Titan Bass Neckband', 'Titan', 11, 1, 'Premium magnetic neckband earphone with 60-hour playtime.', '{"Warranty": "1 Year", "Brand": "Titan"}', 1999, 999, 50, 4.4, 312, 620, 0, NULL, 1, 'titan-bass-neckband', '8518', '2026-08-01 15:18:49.552275');
INSERT INTO `products` (`id`, `title`, `brand`, `category_id`, `seller_id`, `description`, `specs_json`, `mrp`, `selling_price`, `discount_percent`, `rating_avg`, `rating_count`, `units_sold_7d`, `is_deal`, `deal_end_time`, `active`, `slug`, `hsn_code`, `created_at`) VALUES (5, 'Magne-Link Pro Bluetooth', 'Magne', 9, 1, 'Quick sync magnetic switch bluetooth neckband with metallic driver shells.', '{"Warranty": "1 Year", "Brand": "Magne"}', 2499, 1199, 52, 4.1, 80, 45, 0, NULL, 1, 'magne-link-pro-bluetooth', '8518', '2026-08-01 15:18:49.600822');
INSERT INTO `products` (`id`, `title`, `brand`, `category_id`, `seller_id`, `description`, `specs_json`, `mrp`, `selling_price`, `discount_percent`, `rating_avg`, `rating_count`, `units_sold_7d`, `is_deal`, `deal_end_time`, `active`, `slug`, `hsn_code`, `created_at`) VALUES (6, 'Aero Chrono Series 5', 'Aero', 14, 1, 'Chic smartwatch featuring full custom widgets and calling.', '{"Warranty": "1 Year", "Brand": "Aero"}', 8999, 3599, 60, 4.7, 450, 720, 1, '2026-08-02 09:30:16.526869', 1, 'aero-chrono-series-5', '8517', '2026-08-01 15:18:49.634517');
INSERT INTO `products` (`id`, `title`, `brand`, `category_id`, `seller_id`, `description`, `specs_json`, `mrp`, `selling_price`, `discount_percent`, `rating_avg`, `rating_count`, `units_sold_7d`, `is_deal`, `deal_end_time`, `active`, `slug`, `hsn_code`, `created_at`) VALUES (7, 'FitTrack Active Band', 'FitTrack', 13, 1, 'Waterproof fitness band with continuous heart rate tracker.', '{"Warranty": "1 Year", "Brand": "FitTrack"}', 3499, 1799, 48, 4.3, 140, 180, 0, NULL, 1, 'fittrack-active-band', '8517', '2026-08-01 15:18:49.663479');
INSERT INTO `products` (`id`, `title`, `brand`, `category_id`, `seller_id`, `description`, `specs_json`, `mrp`, `selling_price`, `discount_percent`, `rating_avg`, `rating_count`, `units_sold_7d`, `is_deal`, `deal_end_time`, `active`, `slug`, `hsn_code`, `created_at`) VALUES (8, 'Future Vibe AMOLED Watch', 'Future', 14, 1, 'Luxurious metal-crafted AMOLED smartwatch with spatial design widgets.', '{"Warranty": "1 Year", "Brand": "Future"}', 7999, 3999, 50, 4.8, 190, 310, 0, NULL, 1, 'future-vibe-amoled-watch', '8517', '2026-08-01 15:18:49.687281');
INSERT INTO `products` (`id`, `title`, `brand`, `category_id`, `seller_id`, `description`, `specs_json`, `mrp`, `selling_price`, `discount_percent`, `rating_avg`, `rating_count`, `units_sold_7d`, `is_deal`, `deal_end_time`, `active`, `slug`, `hsn_code`, `created_at`) VALUES (9, 'Ultra-Tough Charging Cable', 'Access', 19, 1, 'Nylon-braided 100W USB-C to USB-C fast charging cable.', '{"Warranty": "1 Year", "Brand": "Access"}', 999, 499, 50, 4.5, 310, 450, 0, NULL, 1, 'ultra-tough-charging-cable', '8544', '2026-08-01 15:18:49.718242');
INSERT INTO `products` (`id`, `title`, `brand`, `category_id`, `seller_id`, `description`, `specs_json`, `mrp`, `selling_price`, `discount_percent`, `rating_avg`, `rating_count`, `units_sold_7d`, `is_deal`, `deal_end_time`, `active`, `slug`, `hsn_code`, `created_at`) VALUES (10, 'Dual-Port GaN Charger 65W', 'Access', 20, 1, 'Ultra-compact GaN fast wall charger for phones and laptops.', '{"Warranty": "1 Year", "Brand": "Access"}', 2999, 1499, 50, 4.6, 220, 290, 1, '2026-08-02 05:30:16.526869', 1, 'dual-port-gan-charger-65w', '8504', '2026-08-01 15:18:49.742287');
INSERT INTO `products` (`id`, `title`, `brand`, `category_id`, `seller_id`, `description`, `specs_json`, `mrp`, `selling_price`, `discount_percent`, `rating_avg`, `rating_count`, `units_sold_7d`, `is_deal`, `deal_end_time`, `active`, `slug`, `hsn_code`, `created_at`) VALUES (11, 'Memory Foam Replacement Tips', 'SoundSafe', 21, 1, 'Premium isolation memory foam ear tips (Set of 3 sizes).', '{"Warranty": "1 Year", "Brand": "SoundSafe"}', 799, 399, 50, 4.1, 48, 35, 0, NULL, 1, 'memory-foam-replacement-tips', '8518', '2026-08-01 15:18:49.765472');
INSERT INTO `products` (`id`, `title`, `brand`, `category_id`, `seller_id`, `description`, `specs_json`, `mrp`, `selling_price`, `discount_percent`, `rating_avg`, `rating_count`, `units_sold_7d`, `is_deal`, `deal_end_time`, `active`, `slug`, `hsn_code`, `created_at`) VALUES (12, 'Ghost Phantom Wireless Pro', 'Ghost', 2, 1, 'This product is completely out of stock and should never show in homepage rails.', '{"Warranty": "1 Year", "Brand": "Ghost"}', 5999, 2999, 50, 4.0, 10, 120, 0, NULL, 1, 'ghost-phantom-wireless-pro', '8518', '2026-08-01 15:18:49.803599');

-- Dumping data for table `product_variants`
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (1, 1, 'Charcoal Black', 'SS-AP-BLK', 42, '[{"url": "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (2, 1, 'Frost White', 'SS-AP-WHT', 30, '[{"url": "https://images.unsplash.com/photo-1608156639585-b3a032ef9689?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (3, 2, 'Neon Green', 'EL-BG-GRN', 20, '[{"url": "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (4, 2, 'Cyber Pink', 'EL-BG-PNK', 15, '[{"url": "https://images.unsplash.com/photo-1608156639585-b3a032ef9689?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (5, 3, 'Athletic Blue', 'GR-SA-BLU', 0, '[{"url": "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (6, 3, 'Stealth Black', 'GR-SA-BLK', 25, '[{"url": "https://images.unsplash.com/photo-1608156639585-b3a032ef9689?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (7, 4, 'Pitch Black', 'TT-BN-BLK', 80, '[{"url": "https://images.unsplash.com/photo-1613040809024-b4ef7ba99bc3?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (8, 4, 'Ocean Blue', 'TT-BN-BLU', 50, '[{"url": "https://images.unsplash.com/photo-1546435770-a3e426bf472b?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (9, 5, 'Gunmetal Grey', 'MG-LP-GRY', 30, '[{"url": "https://images.unsplash.com/photo-1613040809024-b4ef7ba99bc3?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (10, 6, 'Platinum Silver', 'AE-C5-SLV', 60, '[{"url": "https://images.unsplash.com/photo-1542496658-e33a6d0d50f6?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (11, 6, 'Rose Gold', 'AE-C5-RGD', 40, '[{"url": "https://images.unsplash.com/photo-1508685096489-7aacd43bd3b1?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (12, 7, 'Neon Orange', 'FT-AB-ORG', 55, '[{"url": "https://images.unsplash.com/photo-1542496658-e33a6d0d50f6?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (13, 7, 'Classic Black', 'FT-AB-BLK', 65, '[{"url": "https://images.unsplash.com/photo-1508685096489-7aacd43bd3b1?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (14, 8, 'Space Grey', 'FV-AW-GRY', 40, '[{"url": "https://images.unsplash.com/photo-1542496658-e33a6d0d50f6?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (15, 9, 'Braided Grey', 'AC-CC-GRY', 120, '[{"url": "https://images.unsplash.com/photo-1601524909162-be87252be298?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (16, 9, 'Carbon Black', 'AC-CC-BLK', 150, '[{"url": "https://images.unsplash.com/photo-1583863788434-e58a36330cf0?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (17, 10, 'Matte White', 'AC-GC-WHT', 80, '[{"url": "https://images.unsplash.com/photo-1601524909162-be87252be298?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (18, 11, 'Classic Black', 'SS-RT-BLK', 60, '[{"url": "https://images.unsplash.com/photo-1583863788434-e58a36330cf0?w=600&auto=format&fit=crop&q=60", "public_id": null}]');
INSERT INTO `product_variants` (`id`, `product_id`, `color`, `sku`, `stock_qty`, `image_urls_json`) VALUES (19, 12, 'Phantom Black', 'GH-PW-BLK', 0, '[{"url": "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=600&auto=format&fit=crop&q=60", "public_id": null}]');

-- Dumping data for table `reviews`
INSERT INTO `reviews` (`id`, `product_id`, `user_id`, `rating`, `text`, `photo_url`, `verified_purchase`, `status`, `seller_response_text`, `seller_responded_at`, `created_at`) VALUES (1, 1, 2, 5, 'Absolutely incredible sound! The ANC blocks out everything on my commute.', 'https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=200', 1, 'visible', NULL, NULL, '2026-08-01 15:18:49.873850');
INSERT INTO `reviews` (`id`, `product_id`, `user_id`, `rating`, `text`, `photo_url`, `verified_purchase`, `status`, `seller_response_text`, `seller_responded_at`, `created_at`) VALUES (2, 1, 2, 4, 'Good fit, premium glass feel, battery lasts forever.', 'https://images.unsplash.com/photo-1608156639585-b3a032ef9689?w=200', 1, 'visible', NULL, NULL, '2026-08-01 15:18:49.873856');
INSERT INTO `reviews` (`id`, `product_id`, `user_id`, `rating`, `text`, `photo_url`, `verified_purchase`, `status`, `seller_response_text`, `seller_responded_at`, `created_at`) VALUES (3, 4, 2, 5, '60 hours is no joke. I charge this neckband once a month. Bass is superb.', 'https://images.unsplash.com/photo-1613040809024-b4ef7ba99bc3?w=200', 1, 'visible', NULL, NULL, '2026-08-01 15:18:49.873858');
INSERT INTO `reviews` (`id`, `product_id`, `user_id`, `rating`, `text`, `photo_url`, `verified_purchase`, `status`, `seller_response_text`, `seller_responded_at`, `created_at`) VALUES (4, 6, 2, 5, 'The AMOLED screen is gorgeous! Calls are crystal clear. Matches my spatial desk look.', 'https://images.unsplash.com/photo-1542496658-e33a6d0d50f6?w=200', 1, 'visible', NULL, NULL, '2026-08-01 15:18:49.873860');
INSERT INTO `reviews` (`id`, `product_id`, `user_id`, `rating`, `text`, `photo_url`, `verified_purchase`, `status`, `seller_response_text`, `seller_responded_at`, `created_at`) VALUES (5, 8, 2, 4, 'Very premium build, metallic bezel looks gorgeous on wrist.', 'https://images.unsplash.com/photo-1508685096489-7aacd43bd3b1?w=200', 1, 'visible', NULL, NULL, '2026-08-01 15:18:49.873862');
INSERT INTO `reviews` (`id`, `product_id`, `user_id`, `rating`, `text`, `photo_url`, `verified_purchase`, `status`, `seller_response_text`, `seller_responded_at`, `created_at`) VALUES (6, 9, 2, 5, 'Heavy duty fast charge cable, worth every single rupee.', 'https://images.unsplash.com/photo-1601524909162-be87252be298?w=200', 1, 'visible', NULL, NULL, '2026-08-01 15:18:49.873864');

-- Dumping data for table `homepage_slides`
INSERT INTO `homepage_slides` (`id`, `type`, `image_url`, `headline`, `subheadline`, `discount_label`, `link_target`, `sort_order`, `active`) VALUES (2, 'hero', 'https://images.unsplash.com/photo-1546868871-7041f2a55e12?w=1200&auto=format&fit=crop&q=80', 'Aero Chrono Series 5', 'Stunning AMOLED screen, calling & active vitals tracker', 'Special Launch Offer', '/products/aero-chrono-series-5', 2, 1);
INSERT INTO `homepage_slides` (`id`, `type`, `image_url`, `headline`, `subheadline`, `discount_label`, `link_target`, `sort_order`, `active`) VALUES (3, 'hero', 'https://images.unsplash.com/photo-1583394838336-acd977736f90?w=1200&auto=format&fit=crop&q=80', 'Titan Bass Neckband', 'Massive 60-hour playtime with instant magnetic controls', 'Save ₹500', '/products/titan-bass-neckband', 3, 1);
INSERT INTO `homepage_slides` (`id`, `type`, `image_url`, `headline`, `subheadline`, `discount_label`, `link_target`, `sort_order`, `active`) VALUES (4, 'feature', 'https://images.unsplash.com/photo-1542496658-e33a6d0d50f6?w=1200&auto=format&fit=crop&q=80', 'Future Vibe AMOLED Watch', 'Discover spatial widgets, premium metal dial, and 7-day battery lifelog.', 'Trending Now', '/products/future-vibe-amoled-watch', 1, 1);

-- Dumping data for table `sessions`
INSERT INTO `sessions` (`id`, `session_token`, `user_id`, `created_at`, `expires_at`) VALUES (1, 'e603e2e7-5794-4b07-abb5-ace5fc707bcf', NULL, '2026-08-01 15:31:17.187491', '2026-08-31 15:31:17.181277');
INSERT INTO `sessions` (`id`, `session_token`, `user_id`, `created_at`, `expires_at`) VALUES (2, 'b50334b4-ab04-4ec9-8439-114fe9f46225', 1, '2026-08-01 15:31:19.693474', '2026-09-01 01:41:41.045956');
INSERT INTO `sessions` (`id`, `session_token`, `user_id`, `created_at`, `expires_at`) VALUES (3, 'df1ec147-c676-4035-b263-5113321ffbd7', NULL, '2026-08-02 01:31:38.458070', '2026-09-01 01:31:38.456264');
INSERT INTO `sessions` (`id`, `session_token`, `user_id`, `created_at`, `expires_at`) VALUES (4, '444f8e26-3232-43f1-ba92-3e09c971d565', NULL, '2026-08-02 01:31:40.219997', '2026-09-01 01:31:40.219247');

-- Dumping data for table `refresh_tokens`
INSERT INTO `refresh_tokens` (`id`, `user_id`, `token_hash`, `expires_at`, `revoked`) VALUES (1, 4, '6b174a86-3178-4a87-976c-f7c1f4b34610', '2026-08-31 15:45:45.048319', 0);
INSERT INTO `refresh_tokens` (`id`, `user_id`, `token_hash`, `expires_at`, `revoked`) VALUES (2, 4, '04da2f54-e40c-41f5-8012-b732d64ce76a', '2026-08-31 15:46:22.324627', 0);
INSERT INTO `refresh_tokens` (`id`, `user_id`, `token_hash`, `expires_at`, `revoked`) VALUES (3, 1, 'c8c9872f-4b08-4806-8b84-c175765f5815', '2026-09-01 01:32:54.058815', 0);
INSERT INTO `refresh_tokens` (`id`, `user_id`, `token_hash`, `expires_at`, `revoked`) VALUES (4, 1, '403e4ea3-959e-4da4-8b17-1378585da3a3', '2026-09-01 01:36:00.955579', 0);
INSERT INTO `refresh_tokens` (`id`, `user_id`, `token_hash`, `expires_at`, `revoked`) VALUES (5, 1, 'aa823506-9c3e-4ce6-b382-a5fff53a8e11', '2026-09-01 01:41:41.045626', 0);

-- Dumping data for table `carts`
INSERT INTO `carts` (`id`, `user_id`, `session_id`, `created_at`, `updated_at`) VALUES (2, 2, 'user-session-token', '2026-08-11 02:02:18.935810', '2026-08-11 02:02:18.935815');

-- Dumping data for table `cart_items`
INSERT INTO `cart_items` (`id`, `cart_id`, `product_id`, `offer_id`, `variant_id`, `qty`, `price_at_add_time`, `created_at`, `updated_at`) VALUES (2, 2, 1, 1, 1, 2, 2999.0, '2026-08-11 02:02:18.951526', '2026-08-11 02:02:18.951531');

-- Dumping data for table `orders`
INSERT INTO `orders` (`id`, `user_id`, `address_id`, `status`, `payment_method`, `payment_status`, `subtotal`, `discount_total`, `delivery_fee`, `tax_amount`, `total`, `coupon_code`, `razorpay_order_id`, `razorpay_payment_id`, `placed_at`, `updated_at`) VALUES (1, 1, 2, 'placed', 'cod', 'paid', 2999.0, 2000.0, 0.0, 0.0, 2999.0, NULL, NULL, NULL, '2026-08-01 15:26:15.925348', '2026-08-01 15:26:15.925352');
INSERT INTO `orders` (`id`, `user_id`, `address_id`, `status`, `payment_method`, `payment_status`, `subtotal`, `discount_total`, `delivery_fee`, `tax_amount`, `total`, `coupon_code`, `razorpay_order_id`, `razorpay_payment_id`, `placed_at`, `updated_at`) VALUES (2, 1, 2, 'placed', 'cod', 'paid', 2999.0, 2000.0, 0.0, 457.47, 2999.0, NULL, NULL, NULL, '2026-08-01 15:28:07.962659', '2026-08-01 15:28:08.000958');

-- Dumping data for table `order_items`
INSERT INTO `order_items` (`id`, `order_id`, `product_id`, `offer_id`, `variant_id`, `qty`, `price_at_purchase`, `hsn_code`, `supplier_id`, `tracking_id`, `item_status`) VALUES (1, 2, 1, 1, 1, 1, 2999.0, '8518', NULL, NULL, 'placed');

-- Dumping data for table `shipments`
INSERT INTO `shipments` (`id`, `order_id`, `shiprocket_shipment_id`, `awb_number`, `carrier_name`, `status`, `estimated_delivery_date`, `created_at`) VALUES (1, 2, 'sr_ship_f0692c74', 'AWBA2DA37CBF6', 'Delhivery', 'created', '2026-08-03 15:28:07.992151', '2026-08-01 15:28:08.006452');

-- Dumping data for table `invoices`
INSERT INTO `invoices` (`id`, `order_id`, `invoice_number`, `gstin`, `tax_breakdown`, `generated_at`) VALUES (1, 2, 'INV-2026-0001', '29AAAAA1111A1Z1', '{"taxable_value": 2541.53, "cgst": 228.74, "sgst": 228.74, "igst": 0.0, "tax_total": 457.47}', '2026-08-01 15:28:08.003350');

-- Dumping data for table `coupon_redemptions`
-- No rows in `coupon_redemptions`

-- Dumping data for table `offers`
INSERT INTO `offers` (`id`, `product_id`, `seller_id`, `price`, `stock`, `fulfillment_speed_days`) VALUES (1, 1, 1, 2999.0, 75, 2);
INSERT INTO `offers` (`id`, `product_id`, `seller_id`, `price`, `stock`, `fulfillment_speed_days`) VALUES (2, 2, 1, 1499.0, 35, 2);
INSERT INTO `offers` (`id`, `product_id`, `seller_id`, `price`, `stock`, `fulfillment_speed_days`) VALUES (3, 3, 1, 2399.0, 25, 2);
INSERT INTO `offers` (`id`, `product_id`, `seller_id`, `price`, `stock`, `fulfillment_speed_days`) VALUES (4, 4, 1, 999.0, 130, 2);
INSERT INTO `offers` (`id`, `product_id`, `seller_id`, `price`, `stock`, `fulfillment_speed_days`) VALUES (5, 5, 1, 1199.0, 30, 2);
INSERT INTO `offers` (`id`, `product_id`, `seller_id`, `price`, `stock`, `fulfillment_speed_days`) VALUES (6, 6, 1, 3599.0, 100, 2);
INSERT INTO `offers` (`id`, `product_id`, `seller_id`, `price`, `stock`, `fulfillment_speed_days`) VALUES (7, 7, 1, 1799.0, 120, 2);
INSERT INTO `offers` (`id`, `product_id`, `seller_id`, `price`, `stock`, `fulfillment_speed_days`) VALUES (8, 8, 1, 3999.0, 40, 2);
INSERT INTO `offers` (`id`, `product_id`, `seller_id`, `price`, `stock`, `fulfillment_speed_days`) VALUES (9, 9, 1, 499.0, 270, 2);
INSERT INTO `offers` (`id`, `product_id`, `seller_id`, `price`, `stock`, `fulfillment_speed_days`) VALUES (10, 10, 1, 1499.0, 80, 2);
INSERT INTO `offers` (`id`, `product_id`, `seller_id`, `price`, `stock`, `fulfillment_speed_days`) VALUES (11, 11, 1, 399.0, 60, 2);
INSERT INTO `offers` (`id`, `product_id`, `seller_id`, `price`, `stock`, `fulfillment_speed_days`) VALUES (12, 12, 1, 2999.0, 0, 2);

-- Dumping data for table `flash_sales`
-- No rows in `flash_sales`

-- Dumping data for table `wishlist_items`
-- No rows in `wishlist_items`

-- Dumping data for table `product_views`
-- No rows in `product_views`

-- Dumping data for table `search_queries`
-- No rows in `search_queries`

-- Dumping data for table `product_questions`
-- No rows in `product_questions`

-- Dumping data for table `product_answers`
-- No rows in `product_answers`

-- Dumping data for table `support_tickets`
-- No rows in `support_tickets`

-- Dumping data for table `support_ticket_messages`
-- No rows in `support_ticket_messages`

-- Dumping data for table `fraud_flags`
-- No rows in `fraud_flags`

-- Dumping data for table `review_flags`
-- No rows in `review_flags`

-- Dumping data for table `shipment_status_events`
-- No rows in `shipment_status_events`

-- Dumping data for table `answer_upvotes`
-- No rows in `answer_upvotes`

-- Dumping data for table `return_requests`
-- No rows in `return_requests`

-- Dumping data for table `wallet_credits`
-- No rows in `wallet_credits`

-- Dumping data for table `subscribers`
-- No rows in `subscribers`

SET FOREIGN_KEY_CHECKS = 1;
