    // Isolated input replay. The packaged game handles aim, arrows, damage and loot.
    if(FParse::Param(FCommandLine::Get(),TEXT("BowCamera"))){
        const int32 F=++DuelFrame;
        int32 Kind=0;
        FParse::Value(FCommandLine::Get(),TEXT("DuelForm="),Kind);
        int32 Tier=0;
        FParse::Value(FCommandLine::Get(),TEXT("BowTier="),Tier);
        const int32 Take=Tier; Tier=Take==2?9:0;
        auto Press=[&](FKey Button,bool Down){
            PC->InputKey(FInputKeyEventArgs(nullptr,INPUTDEVICEID_NONE,Button,Down?IE_Pressed:IE_Released,Down?1.f:0.f,false,0));
        };
        auto ClickKey=[&](FKey Button){Press(Button,true);Press(Button,false);};
        if(F==8) ClickKey(EKeys::Enter);
        if(F==31){
            // Free one slot in the isolated arena arsenal for the actual workshop product.
            for(int32 I=0;I<SurvivalInventory::Slots;++I){
                if(Inventory->GetSlot(I).Type==SurvivalInventory::Item::WoodenClub){Inventory->RemoveItem(I,1);break;}
            }
            DzLoot::Bag Bag;
            const int32 Region=DzHabitat::Order[Tier];
            for(int& Qty:Bag.stock[Region])Qty=8;
            auto Result=DzExpedition::make(Bag,Region,6,[this](SurvivalInventory::Item Product){
                return Inventory->AddItem(static_cast<ESurvivalItem>(Product),1)==1;
            });
            if(Result!=DzExpedition::Result::Done){FPlatformMisc::RequestExit(false);return;}
            for(int32 I=0;I<SurvivalInventory::Slots;++I)
                if(Inventory->GetSlot(I).Type==SurvivalInventory::BowAt(Tier))Inventory->EquipTo(I,11);
        }
        if(F==35) ClickKey(EKeys::Eight);
        if(F>=36 && F<36+Kind) ClickKey(EKeys::Y);
        if(F==40 && CombatWeapon()!=SurvivalInventory::BowAt(Tier)){
            UE_LOG(LogTemp,Error,TEXT("Archery equip failed"));
            FPlatformMisc::RequestExit(false);return;
        }
        static FVector Site;
        if(F==41){
            double X=Take==0?20550.:Take==1?5000.:5883.3459;
            double Y=Take==0?0.:Take==1?3980.:4490.;
            if(Take==3){
                const auto C=DzHabitat::Centre(0);
                for(int32 J=0;J<180;++J){
                    const double Row=C.y-2700.+J*30.;
                    const FVector StartRay=Valley->ValleyOrigin+FVector(C.x-3300.,Row,DzValley::SurfaceZ(C.x,Row)+130.);
                    FVector TreePoint;
                    if(!Valley->TraceTrunk(StartRay,StartRay+FVector(6600,0,0),TreePoint))continue;
                    const auto LocalPoint=TreePoint-Valley->ValleyOrigin;
                    const double H=LocalPoint.Z-DzValley::SurfaceZ(LocalPoint.X,Row);
                    if(H<105. || H>220.)continue;
                    X=LocalPoint.X+8.;Y=Row;break;
                }
            }
            Site=Valley->ValleyOrigin+FVector(X,Y,DzValley::SurfaceZ(X,Y));
            GetCharacterMovement()->StopMovementImmediately();
            SetActorLocation(Valley->ValleyOrigin+FVector(X-540.,Y,DzValley::SurfaceZ(X-540.,Y)+105.),false,nullptr,ETeleportType::TeleportPhysics);
        }
        if(F>=42){
            const bool Second=F>173;
            const double Height=Take==0?0.:Take==2?(Second?59.:27.):(Second?129.:78.);
            const auto To=Site+FVector(0,Take==0?(Second?39.:-39.):0.,Height);
            PC->SetControlRotation((To+FVector(0,0,Tier==9?3.:7.)-FollowCamera->GetComponentLocation()).Rotation());
            if(F==57 || F==181)Press(EKeys::LeftMouseButton,true);
            if(F==137 || F==261)Press(EKeys::LeftMouseButton,false);
            // The first-person arms are not a full third-person avatar.
            if(F>=139)ToolRoot->SetHiddenInGame(true,true);
            if(F==139){
                TourEye=GetWorld()->SpawnActor<ACameraActor>();
                if(TourEye.IsValid()){
                    TourEye->GetCameraComponent()->SetFieldOfView(49.f);
                    PC->SetViewTarget(TourEye.Get());
                }
            }
            if(TourEye.IsValid()){
                const double Arc=FMath::Clamp((F-139.)/290.,0.,1.);
                const auto Focus=Site+FVector(Take==2?-72.:-37.,0.,Take==0?13.:Take==2?50.:104.);
                const auto Eye=Focus+FVector(-125.+Arc*64.,Take==2?265.:-258.,Take==0?151.:Take==2?110.:24.);
                TourEye->SetActorLocationAndRotation(Eye,(Focus-Eye).Rotation());
            }
            if(F>296 && F<491 && (Site-GetActorLocation()).Size2D()>147.)AddMovementInput(FVector(1,0,0),.85f);
            if(F==461 || F==561)ClickKey(EKeys::E);
            if(F==53 || F==168 || F==291 || F==440 || F==477 || F==578 || F==670){
                UE_LOG(LogTemp,Display,TEXT("Archer check take=%d frame=%d pins=%d pick=%d ammo=%d %s"),Take,F,WorldPins.Num(),NearbyWorldPin(),Inventory->CountItem(ESurvivalItem::Branch),*Inventory->GetNotice());
            }
        }
        if(F>=42 && F<=759 && F%3==0){
            const auto Path=FPaths::ProjectSavedDir()/FString::Printf(TEXT("Archery-%d-%04d.png"),Take,F);
            FScreenshotRequest::RequestScreenshot(Path,false,false);
        }
        if(F==780)FPlatformMisc::RequestExit(false);
        return;
    }
